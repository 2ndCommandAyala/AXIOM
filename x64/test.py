"""Observe QEMU processor state and physical page tables, not just guest text."""
from pathlib import Path
import sys, hashlib, json, os, re, select, socket, struct, subprocess, tempfile, time

if not __debug__:
    raise RuntimeError("assertions required")
task = sys.argv[1:] == ['--task']
vault = sys.argv[1:] == ['--vault']
switch = vault or sys.argv[1:] == ['--switch']
review = switch or sys.argv[1:] == ['--review']
retry_shapes = sys.argv[1:] == ['--retry-shapes']
retry = retry_shapes or sys.argv[1:] == ['--retry']
module_shapes = sys.argv[1:] == ['--module-shapes']
module = retry or module_shapes or sys.argv[1:] == ['--module']
order_shapes = sys.argv[1:] == ['--order-shapes']
order = module or order_shapes or sys.argv[1:] == ['--order']
cursor_shapes = sys.argv[1:] == ['--cursor-shapes']
cursor = order or cursor_shapes or sys.argv[1:] == ['--cursor']
reader_shapes = sys.argv[1:] == ['--reader-shapes']
reader = cursor or reader_shapes or sys.argv[1:] == ['--reader']
nested_values = sys.argv[1:] == ['--nested-values']
nested = reader or nested_values or sys.argv[1:] == ['--nested']
translate = nested or sys.argv[1:] == ['--translate']
generate = translate or sys.argv[1:] == ['--generate']
bundle = generate or sys.argv[1:] == ['--bundle']
bind = bundle or sys.argv[1:] == ['--bind']
branch = bind or sys.argv[1:] == ['--branch']
split = branch or sys.argv[1:] == ['--split']
dual = split or sys.argv[1:] == ['--dual']
rule = dual or review or sys.argv[1:] == ['--rule']
mail = rule or sys.argv[1:] == ['--mail']
cold = sys.argv[1:] == ['--cold']
resume = cold or sys.argv[1:] == ['--resume']
receipts = resume or sys.argv[1:] == ['--receipts']
sender_mode = sys.argv[1:] in (['--sender'],['--sender-check'])
restore_mode = sys.argv[1:] in (['--restore'],['--restore-check'],['--restore-arm'])
progress_mode = sys.argv[1:] in (['--progress'],['--progress-check'],['--progress-arm'])
pause = progress_mode or restore_mode or sender_mode or sys.argv[1:] in (['--pause'], ['--pause-check'])
witness = pause or sys.argv[1:] in (['--witness'], ['--witness-check'])
stream = witness or sys.argv[1:] in (['--stream'], ['--stream-check'])
rank = sys.argv[1:] in (['--rank'], ['--rank-check'])
motion = sys.argv[1:] in (['--motion'],['--motion-check'],['--motion-arm'])
observed = motion or rank or stream or sys.argv[1:] in (['--observed'], ['--observed-check'])
timer = observed or receipts or mail or sys.argv[1:] == ['--timer']
assert task or timer or not sys.argv[1:]
image = Path('build/motion.img' if motion else 'build/progress.img' if progress_mode else 'build/pause.img' if pause else 'build/rank.img' if rank else 'build/witness.img' if witness else 'build/stream.img' if stream else 'build/observed.img' if observed else 'build/cold.img' if cold else 'build/resume.img' if resume else 'build/receipts.img' if receipts else 'build/retry.img' if retry else 'build/module.img' if module else 'build/order.img' if order else 'build/cursor.img' if cursor else 'build/reader.img' if reader else 'build/nested.img' if nested else 'build/translate.img' if translate else 'build/generate.img' if generate else 'build/bundle.img' if bundle else 'build/bind.img' if bind else 'build/branch.img' if branch else 'build/split.img' if split else 'build/dual.img' if dual else 'build/vault.img' if vault else 'build/switch.img' if switch else 'build/review.img' if review else 'build/rule.img' if rule else 'build/mail.img' if mail else 'build/timer.img' if timer else 'build/task.img' if task else 'build/x64.img').resolve()
original = image.read_bytes()
assert len(original)==1474560 and original[510:512]==b'\x55\xaa'
if retry:
    assert not any(original[0x4400:0x4c00]) and not any(original[0x8c00:])
elif module:
    assert not any(original[0x2400:0x4c00]) and not any(original[0x8c00:])
elif bundle:
    assert not any(original[0x2400:0x4c00]) and not any(original[0x7c00:])
elif vault or cold or stream:
    assert not any(original[0x2400:0x4800]) and not any(original[0x5400:])
else:
    assert not any(original[0x2400:])
nx = 1 << 63
passed=[]

def build(dest, inject):
    options = [f'-DTEST_{inject}=1'] if inject else []
    if progress_mode: options.append('-DPROGRESS_LAB=1')
    if pause: options.append('-DPAUSE_LAB=1')
    if motion: options.append('-DMOTION_LAB=1')
    if rank: options.append('-DRANK_LAB=1')
    if witness: options.append('-DWITNESS_LAB=1')
    if stream: options += ['-DVAULT_LAB=1', '-DCOLD_LAB=1', '-DSTREAM_LAB=1']
    if observed: options.append('-DOBS_TASK=1')
    if cold: options += ['-DVAULT_LAB=1', '-DCOLD_LAB=1']
    if resume: options.append('-DRESUME_TASK=1')
    if receipts: options.append('-DRECEIPT_TASK=1')
    if retry: options.append('-DRETRY_TASK=1')
    if module: options.append('-DMODULE_TASK=1')
    if order: options.append('-DORDER_TASK=1')
    if cursor: options.append('-DCURSOR_TASK=1')
    if reader: options.append('-DREADER_TASK=1')
    if nested: options.append('-DNESTED_TASK=1')
    if translate: options.append('-DTRANSLATE_TASK=1')
    if generate: options.append('-DGENERATE_TASK=1')
    if bundle: options.append('-DBUNDLE_TASK=1')
    if bind: options.append('-DBIND_TASK=1')
    if branch: options.append('-DBRANCH_TASK=1')
    if split: options.append('-DSPLIT_TASK=1')
    if dual: options.append('-DDUAL_TASK=1')
    if vault: options.append('-DVAULT_LAB=1')
    if switch: options.append('-DSWITCH_TASK=1')
    if review: options.append('-DREVIEW_TASK=1')
    if rule: options.append('-DRULE_TASK=1')
    if mail: options.append('-DMAIL_TASK=1')
    if timer: options.append('-DTIMER_TASK=1')
    if timer or task: options.append('-DUSER_TASK=1')
    subprocess.run(['nasm','-f','bin','-Werror','-w-reloc-abs-word',
                    *options,'x64/boot.asm','-o',dest],check=True)
    if retry:
        from retry_image import default
        dest.write_bytes(default(dest.read_bytes()))
    elif module:
        from source_module import assemble,read_source
        dest.write_bytes(assemble(dest.read_bytes(),read_source()))
    elif bundle:
        from pack import pack
        dest.write_bytes(pack(dest.read_bytes()))

def session(case, cpu='qemu64', memory=32, inject=None, refuse=None, trap=None, event=None, probe=None, disk=None):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        qmp=root/'qmp'
        use=image
        if inject:
            use=root/'probe.img'
            build(use,inject)
        if probe:
            reference = use.read_bytes() if cold else original
            use=root/'data.img'
            use.write_bytes(probe.image(reference))
        before=use.read_bytes()
        cmd=[os.getenv('QEMU','qemu-system-x86_64'),'-machine','pc,accel=tcg',
             '-cpu',cpu,'-m',f'{memory}M','-vga','none','-nic','none',
             '-display','none','-monitor','none','-serial','stdio','-no-reboot',
             '-qmp',f'unix:{qmp},server=on,wait=off','-boot','a',
             '-drive',f'file={use},if=floppy,format=raw,readonly=on']
        if vault or cold or stream:
            disk.attach(root,cmd)
        for env,flag in [('SEABIOS','-bios'),('QEMU_DATA','-L')]:
            if env in os.environ:cmd.extend([flag,os.environ[env]])
        with subprocess.Popen(cmd,stdout=subprocess.PIPE,stdin=subprocess.PIPE if switch or observed else subprocess.DEVNULL,
                              stderr=subprocess.PIPE) as proc:
            try:
                data=b''
                limit=time.monotonic()+7
                observe=inject=='OBSERVE'
                dialogue = None
                if observed:
                    assert probe is None and not cold and not switch
                    dialogue = disk
                    limit += 5
                elif vault:
                    dialogue = disk
                    limit += 10
                elif switch:
                    from switch_test import Dialogue
                    dialogue = Dialogue(case)
                    limit += 10
                while not re.search(rb'(?:READY64|HALT [A-Z0-9_/]+| HALTED)\r\n$',data):
                    if not select.select([proc.stdout],[],[],max(0,limit-time.monotonic()))[0]:
                        raise TimeoutError((case,data))
                    block=os.read(proc.stdout.fileno(),2048)
                    if not block: raise RuntimeError((case,data,proc.stderr.read(512)))
                    data+=block
                    if switch or observed:
                        dialogue.drive(proc.stdin,data)
                    if observe and re.search(rb'LONG64 RAM64 OK E820_COUNT=[0-9A-F]{16}\r\n$',data):
                        break
                lines=data.decode('ascii').splitlines()
                assert lines[0]==('AXIOM 38 / BIOS' if motion else 'AXIOM 37 / BIOS' if progress_mode else 'AXIOM 34 / BIOS' if pause else 'AXIOM 33 / BIOS' if rank else 'AXIOM 32 / BIOS' if witness else 'AXIOM 31 / BIOS' if stream else 'AXIOM 30 / BIOS' if observed else 'AXIOM 29 / BIOS' if cold else 'AXIOM 28 / BIOS' if resume else 'AXIOM 27 / BIOS' if receipts else 'AXIOM 24 / BIOS' if retry else 'AXIOM 23 / BIOS' if module else 'AXIOM 22 / BIOS' if order else 'AXIOM 21 / BIOS' if cursor else 'AXIOM 20 / BIOS' if reader else 'AXIOM 19 / BIOS' if nested else 'AXIOM 18 / BIOS' if translate else 'AXIOM 17 / BIOS' if generate else 'AXIOM 16 / BIOS' if bundle else 'AXIOM 15 / BIOS' if bind else 'AXIOM 14 / BIOS' if branch else 'AXIOM 13 / BIOS' if split else 'AXIOM 12 / BIOS' if dual else 'AXIOM 11 / BIOS' if vault else 'AXIOM 10 / BIOS' if switch else 'AXIOM 09 / BIOS' if review else 'AXIOM 08 / BIOS' if rule else 'AXIOM 07 / BIOS' if mail else 'AXIOM 06 / BIOS' if timer else 'AXIOM 05 / BIOS' if task else 'AXIOM 04 / BIOS'),lines
                with socket.socket(socket.AF_UNIX) as sock:
                    sock.settimeout(4)
                    sock.connect(str(qmp))
                    io=sock.makefile('rwb',buffering=0)
                    assert 'QMP' in json.loads(io.readline())
                    def call(name,**kwargs):
                        sock.sendall(json.dumps(dict(execute=name,arguments=kwargs)).encode()+b'\n')
                        while True:
                            obj=json.loads(io.readline())
                            if 'event' not in obj:
                                assert 'return' in obj,obj
                                return obj['return']
                    call('qmp_capabilities')
                    def registers():
                        return call('human-monitor-command', **{'command-line':'info registers'})
                    def field(name):
                        return int(re.search(r'\b'+name+r'\s*=\s*([0-9a-fA-F]+)',regs)[1],16)
                    def mem(addr,length):
                        dst=root/'bytes'
                        call('pmemsave',val=addr,size=length,filename=str(dst))
                        return dst.read_bytes()
                    if observe:
                        for _ in range(60):
                            if 'CPL=3' in registers():break
                            time.sleep(.01)
                        call('stop')
                        regs=registers()
                        assert 'CPL=3' in regs and 'CS64' in regs and 'HLT=0' in regs
                        assert field('CS')==0x33 and field('SS')==0x3b
                        assert field('RFL') & 0x3200==0
                        assert 0x110000<=field('RIP')<0x111000
                        assert field('RSP')==0x113000 and field('RAX')==68
                        assert field('RDI')==34 and field('CR3')==0x1000
                        pages=struct.unpack('<2048Q',mem(0x1000,0x4000))
                        assert [pages[i]&~0x60 for i in (0,512,1024)]==[0x2007,0x3007,0x4007]
                        assert {i for i,v in enumerate(pages[:1536]) if v}=={0,512,1024}
                        user={i:v&~0x60 for i,v in enumerate(pages[1536:]) if v&4}
                        assert user=={272:0x110005,274:nx|0x112007},user
                        assert not pages[1536+273]
                        assert mem(0x112ff8,8)==struct.pack('<Q',34)
                        io.close()
                        passed.append((case,'CPL3'))
                        print(case,'CPL3; user accessible: 1 RX + 1 RW/NX page',flush=True)
                        return
                    for _ in range(10):
                        regs=registers()
                        if 'HLT=1' in regs:break
                        time.sleep(.01)
                    assert 'HLT=1' in regs,regs[:700]
                    if refuse:
                        assert lines[-1]=='HALT '+refuse,(lines,refuse)
                        assert 'CS64' not in regs and not field('CR0') & 0x80000001
                        assert not any('READY64' in l or 'LONG64' in l for l in lines)
                    else:
                        assert 'CS64' in regs and 'CPL=0' in regs and 'A20=1' in regs
                        assert field('CR0') & 0x80010001 == 0x80010001
                        assert field('CR3')==0x1000 and field('CR4') & 32
                        assert field('EFER') & 0xd00==0xd00 and field('IDT')==0xa000
                        assert field('GDT')==0xb000 and field('TR')==0x20
                        assert mem(0xb100+36,8)==struct.pack('<Q',0x1d000)
                        assert lines[1:3]==['CPU PAE MSR LM NX','E820 OK']
                        assert 0<int(re.fullmatch('LONG64 RAM64 OK E820_COUNT=([0-9A-F]{16})',lines[3])[1],16)<=64
                        entries=struct.unpack('<2048Q',mem(0x1000,0x4000))
                        actual={i:value & ~0x60 for i,value in enumerate(entries) if value}
                        want={0:0x2003,512:0x3003,1024:0x4003}
                        for page in (1,2,3,4,5,8,9,10,11,28,31,256):
                            flags=1 if page in (8,9) else (nx|1 if page in (5,10,11) else nx|3)
                            want[1536+page]=(page<<12)|flags
                        if bundle:
                            for page in (12,13,14):
                                want[1536+page]=nx|(page<<12)|1
                        if retry:
                            want[1536+16]=0x10001|(nx if lines[-1]=='HALT COMPONENT' else 0)
                        if vault or cold or stream:
                            want[1536+12] = 0xc001
                            want[1536+13] = nx|0xd003
                        assert actual==want,(lines,regs[:720],actual)
                        if switch or observed:
                            dialogue.verify(lines,field,mem)
                        elif review:
                            from review_test import check_review
                            check_review(case,probe,inject,lines,field,mem)
                        elif retry:
                            from retry_test import check_retry
                            check_retry(before,probe,inject,lines,field,mem)
                        elif module:
                            from module_test import check_module
                            check_module(before,probe,inject,lines,field,mem)
                        elif order:
                            from order_test import check_order
                            check_order(before,probe,inject,lines,field,mem)
                        elif cursor:
                            from cursor_test import check_cursor
                            check_cursor(before,probe,inject,lines,field,mem)
                        elif reader:
                            from reader_test import check_reader
                            check_reader(before,probe,inject,lines,field,mem)
                        elif nested:
                            from nested_test import check_nested
                            check_nested(before,probe,inject,lines,field,mem)
                        elif translate:
                            from translate_test import check_translation
                            check_translation(before,probe,inject,lines,field,mem)
                        elif generate:
                            from generate_test import check_generated
                            check_generated(before,probe,inject,lines,field,mem)
                        elif bundle:
                            from bundle_test import check_bundle
                            check_bundle(before,probe,inject,lines,field,mem)
                        elif bind:
                            from bind_test import check_bind
                            check_bind(probe,inject,lines,field,mem)
                        elif branch:
                            from branch_test import check_branch
                            check_branch(probe,inject,lines,field,mem)
                        elif split:
                            from split_test import check_split
                            check_split(probe,inject,lines,field,mem)
                        elif dual:
                            from dual_test import check_dual
                            check_dual(probe,inject,lines,field,mem)
                        elif rule:
                            from rule_test import check_rule
                            check_rule(probe,inject,lines,field,mem)
                        elif mail:
                            from mail_test import check_mail
                            check_mail(inject,lines,field,mem)
                        elif cold:
                            disk.verify(lines,field,mem)
                        elif resume:
                            from resume_test import check_resume
                            check_resume(probe,inject,lines,field,mem)
                        elif receipts:
                            from receipt_test import check_receipt
                            check_receipt(probe,inject,lines,field,mem)
                        elif timer:
                            from budget_test import check_pair
                            check_pair(inject,lines,field,mem)
                        elif event:
                            check_task(event,lines,field,mem,inject)
                        elif trap:
                            m=re.fullmatch(r'FAULT VECTOR=(\w+) ERROR=(\w+) RIP=(\w+)(?: CR2=(\w+))? HALTED',lines[-1])
                            assert m,lines
                            vec,err,ip,addr=[int(v,16) if v else None for v in m.groups()]
                            assert 0x1c000<=field('RSP')<0x1d000
                            if inject=='STACK':
                                assert mem(field('RSP')+40,8)==struct.pack('<Q',0x1f000)
                            assert (vec,err,addr)==trap,(lines,trap)
                            if addr is not None:assert field('CR2')==addr
                            assert (ip==0x100000 if inject=='NX' else 0x8000<=ip<0xa000)
                            assert not any('READY64' in line for line in lines)
                        else:
                            assert lines[-1]=='READY64' and field('RSP')==0x20000
                            assert mem(0x100000,8)==struct.pack('<Q',0x4158494f4d363421)
                    io.close()
            finally:
                if proc.poll() is None:
                    if (vault or cold or stream) and disk.cut:
                        proc.kill()
                    else:
                        proc.terminate()
                    proc.wait(timeout=5)
        if vault or cold or stream:
            disk.compare()
        assert use.read_bytes()==before and image.read_bytes()==original
        passed.append((case,lines[-1]))
        print(case,lines[-1],flush=True)

def check_task(event,lines,field,mem,inject):
    # The CPU's original return frame is preserved independently of
    # the monitor log. Compare it before checking the sanitized task exit.
    result,vector,err,addr=event
    assert len(lines)==6 and lines[-1]=='KERNEL READY64',lines
    assert lines[-2]==f'USER {result} VECTOR={vector:016X} ERROR={err:016X}',lines
    assert field('RSP')==0x20000
    frame=struct.unpack('<14Q',mem(0x100100,112))
    v,e,ip,cs,flags,sp,ss,value,code,stack,cr2,saved,ran_code,ran_stack=frame
    assert (v,e)==(vector,err)
    assert (cs,ss,flags&0x3000)==(0x33,0x3b,0),frame
    assert saved==(0x20000 if vector==32 else 0x1d000)-56,frame
    assert struct.unpack('<7Q',mem(saved,56))==frame[:7]
    if vector==32:
        assert value==(102 if inject=='BAD_RESULT' else 68)
        assert sp==(0x112ff8 if inject=='BAD_STACK' else 0x113000)
    else:
        assert value==0 and sp==0x113000
    if addr is not None:
        assert cr2==addr and field('CR2')==addr
    if err & 16 and vector==14:
        assert ip==addr
    else:
        assert 0x110000<=ip<0x111000
    assert code==0x110005 and stack==nx|0x112007
    assert ran_code==code|0x20 and ran_stack==stack|0x60,(hex(ran_code),hex(ran_stack))
    assert mem(0x110000,4096)==bytes(4096) and mem(0x112000,4096)==bytes(4096)
    assert mem(0x100000,8)==struct.pack('<Q',0x4158494f4d363421)
    assert mem(0xb100+102,2)==struct.pack('<H',104)
    gates=mem(0xa000,33*16)
    assert [i for i in range(33) if gates[16*i+5]&0x60]==[32]

with tempfile.TemporaryDirectory() as tmp:
    rebuilt=Path(tmp)/'rebuilt.img'
    build(rebuilt,None)
    assert rebuilt.read_bytes()==original
if motion:
    from motion_test import run
    run(session,original,sys.argv[1]=='--motion-check',sys.argv[1]=='--motion-arm')
    print(len(passed),'motion boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if progress_mode:
    from progress_test import run
    run(session,original,sys.argv[1]=='--progress-check',sys.argv[1]=='--progress-arm')
    print(len(passed),'progress boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if restore_mode:
    from restore_test import run
    run(session,original,sys.argv[1]=='--restore-check',sys.argv[1]=='--restore-arm')
    if passed:
        print(len(passed),'restore boots passed; SHA256',hashlib.sha256(original).hexdigest())
    else:
        print('offline controls passed; no guest started')
    sys.exit(0)
if sender_mode:
    from sender_test import run
    run(session,original,sys.argv[1]=='--sender-check')
    print(len(passed),'sender boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if pause:
    from pause_test import run
    run(session,original,sys.argv[1]=='--pause-check')
    print(len(passed),'operator boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if rank:
    from rank_test import run
    run(session,original,sys.argv[1]=='--rank-check')
    print(len(passed),'ranking boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if witness:
    from stream_test import run
    run(session,original,sys.argv[1]=='--witness-check',witness=True)
    print(len(passed),'witness boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if stream:
    from stream_test import run
    run(session,original,sys.argv[1]=='--stream-check')
    print(len(passed),'stream boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if observed:
    from observed_test import run
    run(session,original,sys.argv[1]=='--observed-check')
    print(len(passed),'observation boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if cold:
    from cold_test import run
    run(session,original)
    print(len(passed),'cold boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if resume:
    from resume_test import run
    run(session,original)
    print(len(passed),'resume boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if receipts:
    from receipt_test import run
    run(session,original)
    print(len(passed),'receipt boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if retry:
    from retry_test import run
    run(session,retry_shapes,original)
    print(len(passed),'retry boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if module:
    from module_test import run
    run(session,module_shapes,original)
    print(len(passed),'module boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if order:
    from order_test import run
    run(session,order_shapes)
    print(len(passed),'order boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if cursor:
    from cursor_test import run
    run(session,cursor_shapes)
    print(len(passed),'cursor boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if reader:
    from reader_test import run
    run(session,reader_shapes)
    print(len(passed),'reader boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if nested_values:
    from nested_test import run_values
    run_values(session)
    print(len(passed),'numeric boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if nested:
    from nested_test import run
    run(session)
    print(len(passed),'nested boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if translate:
    from translate_test import run
    run(session,original)
    print(len(passed),'translator boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if generate:
    from generate_test import run
    run(session)
    print(len(passed),'generation boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if bundle:
    from bundle_test import run
    run(session,original)
    print(len(passed),'component boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if bind:
    from bind_test import run
    run(session)
    print(len(passed),'binding boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if branch:
    from branch_test import run
    run(session)
    print(len(passed),'conditional boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if split:
    from split_test import run
    run(session)
    print(len(passed),'split boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if dual:
    from dual_test import run
    run(session)
    print(len(passed),'dual boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if vault:
    from vault_test import run
    run(session)
    print(len(passed),'vault boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if switch:
    from switch_test import run
    run(session)
    print(len(passed),'switch boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if review:
    from review_test import run
    run(session)
    print(len(passed),'review boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if rule:
    from rule_test import run
    run(session)
    print(len(passed),'rule boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if mail:
    from mail_test import cases
    for variant in cases:
        session(variant or 'deliver',inject=variant)
    session('deliver-max',cpu='max',memory=128)
    session('deliver-low',memory=8)
    print(len(passed),'grant boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if timer:
    from budget_test import scenarios
    for kind in scenarios:
        session(kind or 'timeout',inject=kind)
    session('timeout-max',cpu='max',memory=128)
    session('timeout-low',memory=8)
    print(len(passed),'timer boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
if task:
    session('live',inject='OBSERVE')
    for name in (None,'BAD_RESULT','BAD_STACK'):
        session(name or 'normal',inject=name,event=('REJECT' if name else 'ACCEPT 68',32,0,None))
    for name,vector,err,addr in [
        ('READ',14,5,0x100000), ('WRITE',14,7,0x100000),
        ('IO',13,0,None), ('OUT',13,0,None), ('TEXT',14,7,0x110000),
        ('STACK_EXEC',14,21,0x112000), ('USER_GUARD',14,4,0x111ff8),
        ('KERNEL_EXEC',14,21,0x8000), ('USER_HLT',13,0,None), ('OTHER_GATE',13,250,None)]:
        session(name,inject=name,event=('DENIED',vector,err,addr))
    print(len(passed),'task boots passed; SHA256',hashlib.sha256(original).hexdigest())
    sys.exit(0)
session('8MiB',memory=8)
session('32MiB')
session('128MiB',cpu='max',memory=128)
session('no-long-mode',cpu='qemu32',refuse='LONG_MODE')
session('no-nx',cpu='qemu64,-nx',refuse='NX')
session('no-pae',cpu='qemu64,-pae',refuse='PAE/MSR')
session('low-memory',memory=2,refuse='E820')
session('conflicting-map',inject='CONFLICT',refuse='E820')
session('wrapped-map',inject='WRAP',refuse='E820')
session('invalid-instruction',inject='UD',trap=(6,0,None))
session('unmapped-guard',inject='GUARD',trap=(14,0,0x1eff8))
session('stack-exhaustion',inject='STACK',trap=(14,2,0x1eff8))
session('read-only-code',inject='CODE',trap=(14,3,0x8000))
session('nonexecutable-data',inject='NX',trap=(14,17,0x100000))
print(len(passed),'boots passed; SHA256',hashlib.sha256(original).hexdigest())
