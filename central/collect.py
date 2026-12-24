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
# System counters are distinct from the service's CPU and resident memory.
def system_usage():
    cg = Path('/sys/fs/cgroup')
    mem = {line.split(':')[0]: int(line.split()[1])*1024 for line in
           Path('/proc/meminfo').read_text().splitlines() if line.startswith(('MemTotal:', 'MemAvailable:'))}
    total = mem['MemTotal']
    used = total - mem['MemAvailable']
    limit = cg/'memory.max'
    if limit.exists() and limit.read_text().strip().isdigit():
        cap = int(limit.read_text())
        if 0 < cap <= total:
            total, used = cap, int((cg/'memory.current').read_text())
    def counters():
        fields = list(map(int,Path('/proc/stat').read_text().splitlines()[0].split()[1:9]))
        return sum(fields), fields[3]+fields[4]
    def usage():
        return int(dict(line.split() for line in (cg/'cpu.stat').read_text().splitlines())['usage_usec'])
    quota = (cg/'cpu.max').read_text().split() if (cg/'cpu.max').exists() else []
    if quota and quota[0].isdigit():
        cores = min(len(os.sched_getaffinity(0)),int(quota[0])/int(quota[1]))
        start, first = time.monotonic(), usage()
        time.sleep(0.5)
        cpu = (usage()-first)/((time.monotonic()-start)*10000*cores)
    else:
        start, idle = counters()
        time.sleep(0.5)
        end, rest = counters()
        cpu = 100*(1-(rest-idle)/(end-start))
    return dict(cpu_pct=round(max(0,min(100,cpu)),1),used_bytes=used,total_bytes=total)

try:
    data['system'] = system_usage()
except (OSError,ValueError,KeyError,IndexError,ZeroDivisionError):
    print('System metrics unavailable',flush=True)
tmp=Path('/run/dracorock-snapshot/status.tmp')
tmp.write_text(json.dumps(data))
os.replace(tmp,tmp.with_suffix('.json'))
