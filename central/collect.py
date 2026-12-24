import json, os, sqlite3, subprocess, time
from pathlib import Path

base = Path('/home/mcserver/minecraft_bedrock')
selected = next(line[11:] for line in (base/'server.properties').read_text().splitlines() if line.startswith('level-name='))
worlds = []
for p in sorted((base/'worlds').iterdir()):
    if p.name.startswith('.') or p.is_symlink() or not p.is_dir():
        continue
    info = p/'level.dat'
    if info.is_symlink() or not info.is_file():
        continue
    worlds.append(dict(name=p.name, modified=int(info.stat().st_mtime), selected=p.name == selected))
state = subprocess.check_output(['/usr/bin/systemctl','show','-p','ActiveState','--value','mcbedrock.service'],text=True).strip()
data = dict(ts=int(time.time()),state=state,version=Path('/opt/bedrock-control-pro/VERSION').read_text().strip(),worlds=worlds,sample=None)
try:
    db=sqlite3.connect('file:/var/lib/bedrock-control-pro/monitoring.sqlite3?mode=ro', uri=True,timeout=2)
    db.row_factory=sqlite3.Row
    row=db.execute('SELECT ts,players,cpu_pct,ram_bytes FROM samples ORDER BY ts DESC LIMIT 1').fetchone()
    if row and row['ts'] >= data['ts']-150 and state=='active':
        data['sample']=dict(row)
except sqlite3.Error:
    print('Monitoring unavailable',flush=True)
tmp=Path('/run/dracorock-snapshot/status.tmp')
tmp.write_text(json.dumps(data))
os.replace(tmp,tmp.with_suffix('.json'))
