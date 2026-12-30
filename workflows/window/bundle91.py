"""Private, synthetic, halted media only. No device paths, overwrite or extraction."""
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
from record83 import IDS,SIZE
import json,re

assert __debug__
PIN='a1c0d37740f2ad57c31a029fd7f86493a1d08a85b946e64a2284256882c537b9'
# Public source revision of the unchanged boot image, not a release signature.
SOURCE='1334368d8d0c98cff487bcf40bc1d7af7c13185e'
SLOTS=(0,2,1,3)
NAMES=('preview90.img','base.raw','keep.raw','desk.raw','copy.raw')


def sha(data):
    return sha256(data).hexdigest()


def describe(label,tag,parts):
    assert re.fullmatch('[A-F0-9]{8}',tag) and re.fullmatch('[a-z]+[0-9]*',label)
    assert len(parts)==5 and sha(parts[0])==PIN
    records=[]
    for i,(serial,volume) in enumerate(zip(IDS,parts[1:],strict=True)):
        mark=(serial+' DISPOSABLE QEMU ONLY 83'+tag).encode().ljust(512,bytes(1))
        assert len(volume)==SIZE and volume[:512]==mark
        records.append(dict(name=NAMES[i+1],serial=serial,unit=SLOTS[i],
                            length=len(volume),sha256=sha(volume)))
    return dict(source=SOURCE,snapshot=label,tag=tag,
                boot=dict(name=NAMES[0],length=len(parts[0]),sha256=PIN),media=records)


def canonical(obj):
    return (json.dumps(obj,sort_keys=True,separators=(',',':'))+'\n').encode()


def store(root,label,tag,parts):
    body=canonical(describe(label,tag,parts))
    folder=root/label
    folder.mkdir(mode=0o700)
    for name,part in zip(NAMES+('manifest.json',),parts+(body,),strict=True):
        with (folder/name).open('xb') as f:f.write(part)
    return sha(body)


def readback(root,label,tag,receipt):
    # Receipt and desired label must come from outside the restored directory.
    assert re.fullmatch('[a-z]+[0-9]*',label)
    folder=root/label
    assert folder.is_dir() and not folder.is_symlink()
    assert {p.name for p in folder.iterdir()}==set(NAMES)|{'manifest.json'}
    def read(name,n):
        path=folder/name
        assert path.is_file() and not path.is_symlink() and path.stat().st_size<=n
        return path.read_bytes()
    manifest=read('manifest.json',4096)
    assert sha(manifest)==receipt
    parts=tuple(read(name,SIZE if i else 1474560) for i,name in enumerate(NAMES))
    assert canonical(describe(label,tag,parts))==manifest
    return parts


def restore(root,label,tag,receipt):
    parts=readback(root,label,tag,receipt)
    with TemporaryDirectory() as td:
        for name,data in zip(NAMES,parts,strict=True):
            with (Path(td)/name).open('xb') as f:f.write(data)
        copy=tuple((Path(td)/name).read_bytes() for name in NAMES)
        assert copy==parts==readback(root,label,tag,receipt)
        return copy[1:]


def damage(root,tag,checks):
    # All negative mutations are made in a separate temporary copy.
    label='seal4'
    receipt=checks[label]
    parts=readback(root,label,tag,receipt)
    prior=readback(root,'work7',tag,checks['work7'])
    blank=readback(root,'work0',tag,checks['work0'])
    bad='00000000' if tag!='00000000' else '11111111'
    wrong=parts[2][:44]+bad.encode()+parts[2][52:]
    cases={'short':(1,parts[1][:-1]),'label':(2,wrong),'boot':(0,parts[0][:-1]),
           'swap':(1,parts[2],parts[1]),'oldWork':(1,*prior[1:3]),
           'oldReview':(3,*blank[3:5]),'marker':(4,bytes(SIZE))}
    for key,(pos,*values) in cases.items():
        with TemporaryDirectory() as td:
            base=Path(td)
            assert store(base,label,tag,parts)==receipt
            for i,v in enumerate(values,pos):(base/label/NAMES[i]).write_bytes(v)
            try:restore(base,label,tag,receipt)
            except AssertionError:pass
            else:raise AssertionError(key)
    try:restore(root,label,tag,checks['work8'])
    except AssertionError:pass
    else:raise AssertionError('obsolete receipt')
    assert readback(root,label,tag,receipt)==parts
    return [*cases,'wrongReceipt']
