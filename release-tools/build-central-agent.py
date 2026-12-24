"""Build the signed update's static agent payload and bind it to the setup helper."""
import hashlib, io, re, sys, zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
src = root/'central'
target = root/'app/public/assets/central-agent.zip'
helper = root/'system/usr-local-sbin/bedrock-setup-control'
files = sorted([*src.glob('dracorock-*'),*(src/x for x in
    ('install.sh','sync.py','webpair.py','collect.py','link.py','send.py','worker.py'))])
buf = io.BytesIO()
with zipfile.ZipFile(buf,'w') as archive:
    version = zipfile.ZipInfo('AGENT_VERSION')
    version.create_system = 3
    archive.writestr(version,(root/'VERSION').read_text().strip()+'\n')
    for file in files:
        entry = zipfile.ZipInfo(file.name)
        entry.create_system = 3
        archive.writestr(entry,file.read_bytes().replace(b'\r\n',b'\n'))
data = buf.getvalue()
digest = hashlib.sha256(data).hexdigest()
text = helper.read_text(encoding='utf8')
updated = re.sub(r"expected = '[0-9a-f]+'","expected = '"+digest+"'",text)
if '--check' in sys.argv:
    if data != target.read_bytes() or updated != text or digest not in text:
        sys.exit('Rebuild Central agent with release-tools/build-central-agent.py')
else:
    target.write_bytes(data)
    helper.write_text(updated,encoding='utf8',newline='\n')
