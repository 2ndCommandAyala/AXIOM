"""Black-box serial acceptance. Only the built image enters the VM."""
import hashlib, os, random, select, subprocess, time, re
import socket, tempfile, json, statistics
from oracle import exercise
from contextlib import contextmanager
if not __debug__:
    raise RuntimeError("Tests require Python assertions")
from pathlib import Path

img = Path("build/seed.img")
data = img.read_bytes()
assert len(data) == 1474560 and data[510:512] == b'\x55\xaa'
assert not any(data[16*512:])
cmd = [os.getenv("QEMU", "qemu-system-x86_64"), "-machine", "pc,accel=tcg",
       "-m", "32M", "-display", "none", "-monitor", "none", "-serial", "stdio",
       "-nic", "none", "-vga", "none", "-boot", "a", "-no-reboot",
       "-drive", f"file={img},format=raw,if=floppy,readonly=on"]
if "SEABIOS" in os.environ:
    cmd += ["-bios", os.environ["SEABIOS"]]
if "QEMU_DATA" in os.environ:
    cmd += ["-L", os.environ["QEMU_DATA"]]

def recv(proc):
    end = time.monotonic() + 6
    buf = bytearray()
    while not buf.endswith(b"\r\n> "):
        if not select.select([proc.stdout], [], [], max(0, end - time.monotonic()))[0]:
            raise TimeoutError(bytes(buf))
        b = os.read(proc.stdout.fileno(), 1024)
        if not b:
            raise RuntimeError(("VM exited", bytes(buf)))
        buf.extend(b)
    return buf[:-4].decode("ascii")

boots = checks = 0
timings = {}
@contextmanager
def machine(extra=()):
    global boots
    with subprocess.Popen(cmd+list(extra), stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        try:
            assert recv(proc) == 'AXIOM seed 1 / x86 serial'
            boots += 1
            def check(line, expected):
                global checks
                start = time.monotonic_ns()
                proc.stdin.write(line.encode("ascii")+b"\n")
                proc.stdin.flush()
                actual = recv(proc)
                elapsed = time.monotonic_ns()-start
                assert actual == str(expected), (line, expected, actual)
                checks += 1
                if line.startswith('(stage ') and actual.startswith('PASS'):
                    timings.setdefault('validated stage', []).append(elapsed)
                elif line.startswith('(revert') and actual.startswith('live='):
                    timings.setdefault('revert', []).append(elapsed)
                return actual
            yield check
        finally:
            proc.terminate()
            proc.wait(timeout=4)

def boot(cases):
    with machine() as check:
        for case in cases:
            check(*case)

proof = [
    ("(defun step (x) (+ x 1))", "OK"), ("(step 6)", 7),
    ("(defun step (x) (* x 2))", "OK"), ("(step 6)", 12),
    ("(defun step (x) (+ x))", "ERR"), ("(step 6)", 12),
    ("(rollback)", "RESTORED"), ("(step 6)", 7)]
tests = [("(step 6)", "ERR"), ("(rollback)", "ERR"), ("(+ 20 22)", 42),
         ("(- 0 1)", 65535), ("(* 256 256)", 0), ("(+ 2 (* 3 7))", 23)] + proof + [
    ("(rollback)", "ERR"), ("(step (step 6))", 8),
    ("(+ (step 9) (step 0))", 11), ("(defun square (x) (* x x))", "OK"),
    ("(step 6)", "ERR"), ("(square 12)", 144)]
bad = ["()", "(+ 1)", "(+ 2 2) 5", "(defun x (x) x)", "(defun abc (y) y)",
       "(defun square (x) (square x))", "(defun square (x) x)!", "x",
       "(defun abcdefghijklm (x) x)", "(defun defun (x) x)", "(rollback ) 1",
       "(square 2 3)", "(+1 2)", "(rollbackx)", "(square 1x)", "1"*128,
       "(defun fail (x) 0)" + " "*113, "3\x00", "("*127]
tests += [(item, "ERR") for item in bad]
tests += [("9"*127, int("9"*127) % 65536), ("(square 5)", 25), ("(rollback)", "RESTORED"),
          ("(step 6)", 7), ("(defun a (x) (- (* x x) 1))", "OK"), ("(a (a 3))", 63)]
rng = random.Random(42)
for _ in range(100):
    a,b,c = [rng.randrange(65536) for _ in range(3)]
    tests.append((f"(- (* {a} {b}) (a {c}))", (a*b-c*c+1) % 65536))
boot(tests)
boot([("(step 6)", "ERR"), ("(rollback)", "ERR"), ("(+ 1 2)", 3)])
assert checks == 148
base = '(stage x)'
double = '(stage (* x 2))'
equivalent = '(stage (+ x x))'
def state(live, prior=0, staged=0):
    return f'live={live} prior={prior} staged={staged}'
def sources(live, prior='-', staged='-'):
    return f'live={live}\r\nprior={prior}\r\nstaged={staged}'
def passed(version):
    return f'PASS 51/51 id={version}'

with machine() as check:
    check('(status)', state(1))
    check('(inspect)', sources(base))
    check('(policy)', 'x=0..50; y(0)=0; x<=y<=100; nondecreasing; checked u16')
    check('(trace)', 'BUILTIN')
    check('(revert)', 'ERR')
    check('(activate 0)', 'ERR')
    check('(shadow 1)', 'ERR')
    check('(stage (* x 3))', 'REJECT ceiling x=34 y=102')
    check('(quota 2)', 2)
    check('(trace)', 'REJECT ceiling x=34 y=102')
    check('(status)', state(1))
    check(double, passed(2))
    check('(status)', state(1,0,2))
    check('(inspect)', sources(base, '-', double))
    check('(trace)', passed(2))
    for n in range(51):
        check(f'(quota {n})', n)
        check(f'(shadow {n})', 2*n)
    check('(activate 2)', state(2,1))
    for n in range(51):
        check(f'(quota {n})', 2*n)
    for expr, decision in [
        ('(* x 3)', 'ceiling x=34 y=102'),
        ('(+ x 1)', 'idle x=0 y=1'),
        ('0', 'shortfall x=1 y=0'),
        ('(- x 1)', 'arithmetic x=0'),
        ('(* 65535 x)', 'ceiling x=1 y=65535'),
        ('(+ x (* 0 (+ x 65535)))', 'arithmetic x=1'),
        ('(* 0 (* 256 256))', 'arithmetic x=0'),
        ('(- (* x 10) (* x x))', 'decrease x=6 y=24'),
        ('(* x x)', 'ceiling x=11 y=121')]:
        check(f'(stage {expr})', 'REJECT '+decision)
        check('(quota 20)', 40)
        check('(trace)', 'REJECT '+decision)
        check('(status)', state(2,1))
        check('(inspect)', sources(double,base))
    for name in ('stage','status','activate','inspect','trace','policy','quota','revert','shadow'):
        check(f'(defun {name} (x) 0)', 'ERR')
    check('(defun sample (x) (+ x 5))', 'OK')
    check('(sample 1)', 6)
    for invalid in ('(stage 65536)', '(stage (quota 2))','(stage (sample x))',
                    '(stage x) (activate 3)', '(stage (+ x))', '(stage x 2)',
                    '(stage (stage x))', '(stage (+ x 9999999999999999999999999))'):
        check(invalid, 'ERR')
        check('(trace)', 'INVALID')
        check('(status)', state(2,1))
    for invalid in ('(quota 51)','(quota 65536)','(quota -1)','(quota x)',
                    '(quota 1 2)','(quota (+ 1 2))','(quota 2) 0','(status 1)',
                    '(activate 65538)', '(activate)', '(inspect 1)'):
        check(invalid, 'ERR')
    check(base, passed(3))
    check('(stage (* x 3))', 'REJECT ceiling x=34 y=102')
    check('(activate 3)', 'ERR')
    check(base, passed(4))
    check('(stage (+ x))', 'ERR')
    check('(activate 4)', 'ERR')
    check(base, passed(5))
    check('1'*128, 'ERR')
    check('(activate 5)', 'ERR')
    check(base, passed(6))
    check('(activate 5)', 'ERR')
    check('(activate 6)', 'ERR')
    check(base, passed(7))
    check('(revert)', state(1))
    check('(quota 34)', 34)
    check('(revert)', 'ERR')
    check('(activate 7)', 'ERR')
    check('(status)', state(1))
    check('(stage (* x 2))', passed(8))
    check('(activate 8)', state(8,1))
    check(equivalent, passed(9))
    check('(activate 9)', state(9,8))
    check(base, passed(10))
    check('(activate 10)', state(10,9))
    check(double, passed(11))
    # Capture actual sources, excluding the unapproved trial on replay.
    snapshot = check('(inspect)', sources(base,equivalent,double))
    check('(status)', state(10,9,11))

with machine() as check:
    check('(status)', state(1))
    check('(inspect)', sources(base))
    lines = snapshot.split('\r\n')
    for v, row in enumerate((lines[1], lines[0]), 2):
        expr = row.split('=',1)[1]
        assert re.fullmatch(r'\(stage [0-9x()+* -]+\)', expr)
        check(expr, passed(v))
        check(f'(activate {v})', state(v,v-1))
    check('(inspect)', sources(base,equivalent))
    check('(quota 34)',34)
    check('(revert)', state(2))
    check('(quota 34)',68)
    check('(activate 11)', 'ERR')
    check('(status)', state(2))
# Inspect only the 4,000-byte synthetic VGA text page. No guest agent,
# network endpoints or guest side instrumentation.
with machine() as check:
    exercise(check)

with tempfile.TemporaryDirectory() as temp:
    path = Path(temp)
    sockname = str(path / 'qmp')
    vga = 'VGA'
    if 'SEABIOS' in os.environ:
        vga += ',romfile='+str(Path(os.environ['SEABIOS']).with_name('vgabios-stdvga.bin'))
    with machine(['-device', vga, '-qmp', f'unix:{sockname},server=on,wait=off']) as check:
        with socket.socket(socket.AF_UNIX) as client:
            client.settimeout(4)
            client.connect(sockname)
            protocol = client.makefile('rwb',buffering=0)
            assert 'QMP' in json.loads(protocol.readline())
            def qmp(name, **args):
                protocol.write(json.dumps(dict(execute=name, arguments=args)).encode()+b'\n')
                while True:
                    msg = json.loads(protocol.readline())
                    if 'event' not in msg:
                        assert 'return' in msg,msg
                        return msg['return']
            qmp('qmp_capabilities')
            def screen(expect):
                target = path/'vga.bin'
                qmp('pmemsave',val=0xb8000,size=4000,filename=str(target))
                text = target.read_bytes()[::2].decode('cp437')
                rows = [text[n:n+80].strip() for n in range(0,2000,80)]
                for n,content in expect.items():
                    assert rows[n] == content, (n,content,rows)
            screen({5:'LIVE       1 (stage x)',8:'STAGED     -',11:'ROLLBACK   -',14:'LAST TEST  BUILTIN'})
            check(double,passed(2))
            check('(shadow 34)',68)
            screen({8:'STAGED     2 '+double,14:'LAST TEST  PASS 51/51 id=2',16:'LAST QUERY id=2 x=34 y=68'})
            check('(activate 2)',state(2,1))
            check('(quota 34)',68)
            check('(stage (* x 3))','REJECT ceiling x=34 y=102')
            screen({5:'LIVE       2 '+double,8:'STAGED     -',11:'ROLLBACK   1 '+base,
                    14:'LAST TEST  REJECT ceiling x=34 y=102',16:'LAST QUERY id=2 x=34 y=68'})
            qmp('screendump',filename=str(Path('build/monitor.ppm').resolve()))
            check('(revert)',state(1))
            check('(quota 34)',34)
            screen({5:'LIVE       1 '+base,11:'ROLLBACK   -',16:'LAST QUERY id=1 x=34 y=34'})
            protocol.close()
print("Boots:", boots, "serial checks passed:", checks, "VGA snapshots: 4")
print("SHA256:", hashlib.sha256(data).hexdigest())
for label, values in timings.items():
    print(label, len(values), "host roundtrips, median/max microseconds:",
          int(statistics.median(values)/1000), int(max(values)/1000))
