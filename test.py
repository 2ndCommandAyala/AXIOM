"""Black-box serial acceptance. Only the built image enters the VM."""
import hashlib, os, random, select, subprocess, time
from pathlib import Path

img = Path("build/seed.img")
data = img.read_bytes()
assert len(data) == 1474560 and data[510:512] == b'\x55\xaa'
assert not any(data[9*512:])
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

def boot(cases):
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        try:
            assert recv(proc) == 'AXIOM seed 0 / x86 serial'
            for line, expected in cases:
                proc.stdin.write(line.encode("ascii")+b"\n")
                proc.stdin.flush()
                actual = recv(proc)
                assert actual == str(expected), (line, expected, actual)
        finally:
            proc.terminate()
            proc.wait(timeout=4)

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
print("Boots: 2; serial checks passed:", len(tests)+3)
print("SHA256:", hashlib.sha256(data).hexdigest())
for line, result in proof:
    print(line, "->", result)
