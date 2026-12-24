"""One local request per systemd socket connection. No shell or arbitrary command."""
import json,re,subprocess,sys,shutil
from pathlib import Path

CONTROL='bedrock-panel-control'
CONSOLE='bedrock-console-manager'
WORLD='bedrock-world-manager'
BACKUP='dracorock-backup-manager'

def call(helper,*args,body=''):
    p=subprocess.run(['/usr/bin/sudo','-n','/usr/local/sbin/'+helper,*args],
                     input=body,text=True,capture_output=True,timeout=420)
    if p.returncode:
        try: msg=json.loads(p.stdout)['error']
        except (ValueError,KeyError,TypeError): msg=p.stderr.strip()[:240] or 'Auftrag abgelehnt'
        raise ValueError(msg)
    if helper==CONTROL:
        job=re.fullmatch('JOB_ID=([0-9a-f]{32})',p.stdout.strip())
        if not job:raise ValueError('Keine Auftragsnummer erhalten')
        return {'job':job[1]}
    return json.loads(p.stdout)

def check(ok):
    if not ok: raise ValueError('Ungültige Eingabe oder Bestätigung')

def dispatch(d):
    check(isinstance(d,dict) and all(isinstance(v,str) and len(v)<=3500 and not any(ord(c)<32 for c in v) for v in d.values()))
    op=d.get('op')
    name=d.get('name','')
    target=d.get('target','')
    confirm=d.get('confirm','')
    key=d.get('id','')
    if op in ('select','create','duplicate','rename','delete','world-backup','chunks','restore'):
        if dispatch({'op':'service'})['state']!='inactive':
            raise ValueError('Minecraft zuerst vollständig stoppen.')
    if op=='service':
        r=subprocess.run(['/usr/bin/systemctl','show','-p','ActiveState','--value','mcbedrock.service'],capture_output=True,text=True,check=True)
        return {'state':r.stdout.strip()}
    if op in ('start','stop','restart','backup'):
        check(confirm==op)
        return call(CONTROL,op)
    if op=='job':
        check(re.fullmatch('[a-f0-9]{32}',key))
        j=json.loads(Path('/run/bedrock-panel-jobs',key+'.json').read_text())
        return {k:j.get(k) for k in ('action','state','message')}
    if op=='console':
        r=call(CONSOLE,'tail')
        return {'logs':r['logs'][-50000:],'columns':r.get('columns')}
    if op in ('say','minecraft'):
        check(0<len(name)<=180)
        return call(CONSOLE,'send',op,name)
    if op=='players':
        history=call('bedrock-monitor-manager','player-history')
        try: live=call(CONSOLE,'online')
        except ValueError as e: live={'error':str(e)}
        return {'sessions':history['sessions'],'live':live}
    if op=='schedule':
        check(confirm=='schedule')
        return call(BACKUP,'schedule-save',body=d['settings'])
    if op=='chunks':
        plan=json.loads(d['plan'])
        check(isinstance(plan,dict) and set(plan)<=set(('dim','name','mode','zones','target','confirm')))
        return call(WORLD,'chunks',json.dumps(plan,ensure_ascii=False,separators=(',',':')))
    if op=='worlds':return call(WORLD,'list')
    if op in ('select','create','duplicate','rename','delete','world-backup'):
        check(name and len(name)<=80 and name not in ('.','..') and '/' not in name)
        if op=='delete':
            check(confirm==name)
            return call(WORLD,'delete',name,confirm)
        if op in ('duplicate','rename'):
            check(target and len(target)<=80)
            return call(WORLD,op,name,target)
        if op=='create':return call(WORLD,'create',name,d.get('seed',''))
        return call(WORLD,'backup' if op=='world-backup' else 'select',name)
    if op=='backups':
        data=call(BACKUP,'list')
        data['settings']=call(BACKUP,'status').get('settings')
        return data
    if op in ('delete-backup','preview','restore','download'):
        check(re.fullmatch('[a-f0-9]{64}',key))
        if op=='delete-backup':
            data=call(BACKUP,'list')
            check(confirm and any(b['id']==key and b['name']==confirm for k in ('server','worlds') for b in data[k]))
            return call(BACKUP,'delete',body=key+'\n')
        if op=='preview':return call(BACKUP,'restore-preview',body=json.dumps({'id':key}))
        if op=='restore':
            check(target and confirm==target and target in call(BACKUP,'restore-preview',body=json.dumps({'id':key}))['targets'])
            return call(CONTROL,'restore-world',body=json.dumps({'id':key,'target':target}))
        return download(key)
    raise ValueError('Nicht unterstützte Aktion')

def download(key):
    with subprocess.Popen(['/usr/bin/sudo','-n','/usr/local/sbin/'+BACKUP,'download'],
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE) as p:
        p.stdin.write((key+'\n').encode());p.stdin.close()
        meta=json.loads(p.stdout.readline(4096))
        if not meta.get('size'):raise ValueError(meta.get('error','ZIP nicht verfügbar'))
        print(json.dumps({'stream':meta['size']}),flush=True)
        shutil.copyfileobj(p.stdout,sys.stdout.buffer,262144)
        return None

if __name__=='__main__':
    try:
        r=dispatch(json.loads(sys.stdin.buffer.readline(8192)))
        if r is not None:print(json.dumps(r))
    except (ValueError,OSError,KeyError,subprocess.SubprocessError,TypeError) as exc:
        print(json.dumps({'error':str(exc)[:320]}))
