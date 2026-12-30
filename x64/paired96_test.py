"""Run the entire unchanged shift suite with the paired journal image."""
from pathlib import Path
from hashlib import sha256
import device96 as machine
import leave96_test as trial

assert __debug__
PIN='db1dc5e58063346eb5c55e68975b9e467bac786d104734e8dc4271d65ec77727'
IMAGE=Path('build/paired96.img').read_bytes()
assert sha256(IMAGE).hexdigest()==PIN
assert machine.IMAGE==trial.IMAGE and machine.PIN==trial.PIN
assert b'SEED 96B' in IMAGE[512:4608] and b'SEED 96B' not in trial.IMAGE[512:4608]
assert IMAGE[4608:72*512]==trial.IMAGE[4608:72*512]
assert IMAGE[84*512:]==trial.IMAGE[84*512:]


def mount():
    trial.IMAGE=machine.IMAGE=IMAGE
    trial.PIN=machine.PIN=PIN


if __name__=='__main__':
    mount()
    trial.main()
