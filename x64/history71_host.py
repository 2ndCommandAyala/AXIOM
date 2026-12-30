"""Use the keyboard trial's SQL-based reference to feed the host scanner."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from history71_test import Model, EVENTS

m=Model(EVENTS+[v[:3] for v in EVENTS[:8]])
with TemporaryDirectory() as d:
    exe=Path(d)/'check'
    subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-Wno-unused-function',
                    'x64/history71_host.c','-o',exe],check=True)
    subprocess.run([exe],input=m.log,check=True)
