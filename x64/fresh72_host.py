"""Pass only the raw model sectors to the host copy of the admission routine."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from fresh72_test import pair,Model,EVENTS

volumes=pair(Model(EVENTS+[v[:3] for v in EVENTS[:8]]))
with TemporaryDirectory() as d:
    exe=Path(d)/'check'
    subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-Wno-unused-function',
                    'x64/fresh72_host.c','-o',exe],check=True)
    subprocess.run([exe],input=b''.join(d[512:49*512] for d in volumes),check=True)
