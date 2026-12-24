import ssl,http.client,socket,json,time,threading,logging
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

p=Path('/etc/dracorock-agent')
ctx=ssl.create_default_context(cafile=str(p/'ca.crt'))
ctx.load_cert_chain(p/'client.crt',p/'client.key')
def post(path,body,headers=None):
    con=http.client.HTTPSConnection((p/'host').read_text().strip(),9443,context=ctx,timeout=1000 if path.startswith("blob/") else 45)
    try:
        con.request('POST','/v1/'+path,body,headers or {'Content-Type':'application/json'})
        res=con.getresponse()
        data=res.read(16384)
        if res.status not in (200,204):raise ValueError('HTTP '+str(res.status))
        return json.loads(data) if data else None
    finally:con.close()

slots=threading.BoundedSemaphore(4)
def execute(job):
    try:
        if abs(time.time()-job['issued'])>10: return
        with socket.socket(socket.AF_UNIX) as sock:
            sock.settimeout(450)
            sock.connect('/run/dracorock-commands.sock')
            sock.sendall(json.dumps(job['request'],ensure_ascii=False).encode()+b'\n')
            sock.shutdown(socket.SHUT_WR)
            with sock.makefile('rb') as f:
                line=f.readline(12000000)
                if len(line)>11999999:line=b'{"error":"Antwort zu gross"}'
                data=json.loads(line)
                if 'stream' in data:
                    post('blob/'+job['id'],f,{'Content-Length':str(data['stream']),'Content-Type':'application/zip'})
                else:post('result/'+job['id'],line)
    except Exception:
        logging.exception('AuftragsÃƒÂ¼bertragung fehlgeschlagen')
        try:post('result/'+job['id'],b'{"error":"Agent konnte den Auftrag nicht abschliessen."}')
        except Exception:pass
    finally:slots.release()

if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=4) as pool:
        while True:
            slots.acquire()
            try:
                job=post('poll',b'{}')
                if job:
                    pool.submit(execute,job)
                    continue
            except Exception:
                logging.exception('Central nicht erreichbar')
                time.sleep(5)
            slots.release()
