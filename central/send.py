import http.client, ssl, json, time
from pathlib import Path

p=Path('/etc/dracorock-agent')
data=Path('/run/dracorock-snapshot/status.json').read_bytes()
if abs(time.time()-json.loads(data)['ts'])>60:
    raise RuntimeError('Snapshot stale')
ctx=ssl.create_default_context(cafile=str(p/'ca.crt'))
ctx.load_cert_chain(p/'client.crt',p/'client.key')
conn=http.client.HTTPSConnection((p/'host').read_text().strip(),9443,context=ctx,timeout=8)
conn.request('POST','/v1/report',data,{'Content-Type':'application/json'})
result=conn.getresponse()
if result.status!=204:
    raise RuntimeError('Report rejected: '+str(result.status))
conn.close()
