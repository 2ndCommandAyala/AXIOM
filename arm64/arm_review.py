"""No guest answer key: inspect PL011, physical RAM and independent indices."""
import json
import os
from pathlib import Path
import random
import re
import select
import socket
from struct import pack
import subprocess
from tempfile import TemporaryDirectory
import time


def run_arm(queues,disks,progress=None):
    inputs=[('queues',0x42000000,queues),('disks',0x41000000,disks)]
    elf,version='build/restore-arm.elf',b'36'
    if progress is not None:
        assert len(progress)==14*1024
        inputs.append(('progress',0x42200000,progress))
        elf,version='build/progress-arm.elf',b'37'
    assert len(queues)==14*1024 and len(disks)==14*1048576
    return run_image(elf,inputs,version)


def run_motion(payload):
    assert len(payload)==32*161
    return run_image('build/motion-arm.elf',[('simulation',0x42000000,payload)],b'38')


def run_image(elf,inputs,version):
    with TemporaryDirectory() as work:
        root=Path(work)
        qmp=root/'qmp'
        args=[os.getenv('QEMU_ARM','qemu-system-aarch64'),'-machine','virt,accel=tcg',
              '-cpu','cortex-a53','-m','128M','-smp','1','-nodefaults','-display','none',
              '-serial','stdio','-nic','none','-no-reboot','-monitor','none',
              '-qmp',f'unix:{qmp},server=on,wait=off','-kernel',elf]
        if 'QEMU_DATA' in os.environ:
            args.extend(['-L',os.environ['QEMU_DATA']])
        for name,addr,blob in inputs:
            (root/name).write_bytes(blob)
            args.extend(['-device',f'loader,file={root/name},addr={addr},force-raw=on'])
        with subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE) as p:
            try:
                data=b''
                limit=time.monotonic()+45
                while not data.endswith(b'END'+version+b'\n'):
                    if not select.select([p.stdout],[],[],max(0,limit-time.monotonic()))[0]:
                        raise TimeoutError(('ARM guest',data[:240]))
                    block=os.read(p.stdout.fileno(),512)
                    if not block:
                        raise RuntimeError(p.stderr.read(400))
                    data+=block
                    assert len(data)<(33000 if version in (b'39',b'61') else 8400 if version==b'38' else 1400 if version==b'51' else 512)
                if version==b'51':
                    assert re.fullmatch(rb'AXIOM51 ARM64\n([0-3]{32}\n){40}END51\n',data),data[:70]
                    result=bytes(c-48 for row in data.splitlines()[1:-1] for c in row)
                elif version in (b'38',b'39',b'61'):
                    rows={b'38':b'32',b'39':b'128',b'61':b'44'}[version]
                    pattern=b'AXIOM'+version+rb' ARM64\n([0-9a-f]{256}\n){'+rows+b'}END'+version+b'\n'
                    assert re.fullmatch(pattern,data),data[:64]
                    result=bytes.fromhex(b''.join(data.splitlines()[1:-1]).decode('ascii'))
                else:
                    assert re.fullmatch(b'AXIOM'+version+rb' ARM64\n([0-7]{14}\n){14}END'+version+b'\n',data),data
                    result=bytes(c-48 for row in data.splitlines()[1:-1] for c in row)
                with socket.socket(socket.AF_UNIX) as sock:
                    sock.settimeout(10)
                    sock.connect(str(qmp))
                    with sock.makefile('rwb',buffering=0) as io:
                        assert 'QMP' in json.loads(io.readline())
                        def call(op,**kw):
                            sock.sendall(json.dumps(dict(execute=op,arguments=kw)).encode()+b'\n')
                            while True:
                                reply=json.loads(io.readline())
                                if 'event' not in reply:
                                    assert 'return' in reply,reply
                                    return reply['return']
                        call('qmp_capabilities')
                        call('stop')
                        regs=call('human-monitor-command',**{'command-line':'info registers'})
                        assert 'EL1h' in regs and re.search(r'PC=0*4008[0-9a-fA-F]{4}',regs),regs[:890]
                        for pos,blob in [(0x42100000,result)]+[(addr,blob) for _,addr,blob in inputs]:
                            dest=root/'memory'
                            call('pmemsave',val=pos,size=len(blob),filename=str(dest))
                            assert dest.read_bytes()==blob
                return result
            finally:
                if p.poll() is None:
                    p.terminate()
                p.wait(timeout=6)


def review(tests):
    import restore
    from hashlib import sha256
    elf=Path('build/restore-arm.elf')
    frozen=elf.read_bytes()
    assert frozen[:6]==b'\x7fELF\x02\x01' and frozen[18:20]==b'\xb7\x00'
    ids=[(key,i) for key,case in tests.items() for i in range(len(case[3]))]
    assert len(ids)==14
    answers=[]
    for seed in (3601,3602):
        rng=random.Random(seed)
        queues=rng.sample(ids,14)
        disks=rng.sample(ids,14)
        payload=bytearray()
        for key,i in queues:
            db=tests[key][3][i][0]
            stream,batches=restore.queue(db.read_bytes())
            rows=b''.join(row[1] for row in batches)
            codes=b''.join(row[2] or b'' for row in batches)
            ends=bytes(base+len(data)//3 for base,data,_ in batches)
            header=pack('<IBBB9x',stream,len(rows)//3,len(codes),len(ends))
            payload+=header+rows.ljust(600,b'\0')+codes.ljust(200,b'\0')+ends.ljust(208,b'\0')
        images=b''.join(tests[k][3][j][1].read_bytes() for k,j in disks)
        actual=run_arm(bytes(payload),images)
        expected=bytearray()
        for key,i in queues:
            for other,j in disks:
                try:
                    host=restore.compare(tests[key][3][i][0],tests[other][3][j][1]).generation
                except restore.Mismatch:
                    host=0
                known=j+1 if key==other and j in (i,i+1) else 0
                assert host==known
                expected.append(known)
        assert actual==expected and actual.count(0)==170
        assert elf.read_bytes()==frozen
        answers.append(actual)
        print('ARM64',seed,'196 host and index matches; input RAM unchanged; UART=RAM',sha256(actual).hexdigest(),flush=True)
    assert answers[0]!=answers[1]
    print('two ARM permutations; ELF SHA256',sha256(frozen).hexdigest(),flush=True)
