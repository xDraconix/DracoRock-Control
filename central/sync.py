"""Synchronize already paired agents using only the verified local release payload."""
from pathlib import Path
import fcntl
import os
import stat
import subprocess
import tempfile

SOURCE = Path(__file__).resolve().parent
TARGET = Path('/opt/dracorock-agent')
CONFIG = Path('/etc/dracorock-agent')
LOCK = Path('/run/dracorock-webpair.lock')
SCRIPTS = ('collect.py', 'worker.py', 'send.py', 'link.py')


def trusted(path, directory=False):
    st = path.lstat()
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    if not kind(st.st_mode) or st.st_uid != 0 or st.st_mode & 0o022:
        raise RuntimeError('Unsicheres Agentenziel: '+str(path))


def replace(path, data):
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix='.agent-')
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fchmod(fd, 0o644)
            os.fsync(fd)
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def reload_link():
    subprocess.run(['/usr/bin/systemctl','try-restart','dracorock-link.service'],
                   check=True,timeout=10)


def sync():
    if not TARGET.exists() or not (CONFIG/'client.crt').is_file():
        return False
    trusted(TARGET, True)
    trusted(CONFIG, True)
    # Early installations use a fixed host in their transport scripts.
    names = SCRIPTS if (CONFIG/'host').is_file() else SCRIPTS[:2]
    changes = {}
    for name in names:
        dst = TARGET/name
        trusted(dst)
        old = dst.read_bytes()
        new = (SOURCE/name).read_bytes()
        compile(new, name, 'exec')
        if new != old:
            changes[dst] = (old, new)
    version = (SOURCE/'AGENT_VERSION').read_bytes()
    marker = TARGET/'AGENT_VERSION'
    if not changes and marker.is_file() and marker.read_bytes() == version:
        return False
    backup = TARGET/'.previous'
    backup.mkdir(mode=0o700,exist_ok=True)
    trusted(backup, True)
    for dst,(old,_) in changes.items():
        replace(backup/dst.name, old)
    applied = []
    restart = TARGET/'link.py' in changes
    try:
        for dst,(_,new) in changes.items():
            replace(dst,new)
            applied.append(dst)
        if restart:
            reload_link()
        replace(marker,version)
    except BaseException:
        for dst in reversed(applied):
            replace(dst,changes[dst][0])
        if restart and TARGET/'link.py' in applied:
            reload_link()
        raise
    print('Central-Agent aktualisiert:',version.decode().strip(),', '.join(p.name for p in applied))
    return True


if __name__ == '__main__':
    os.umask(0o077)
    with LOCK.open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        sync()
