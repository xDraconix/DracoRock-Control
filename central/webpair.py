"""Local panel bridge. Input comes only from stdin, never argv."""
import base64, http.client, ipaddress, json, os, re, ssl, subprocess, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
AGENT = Path('/etc/dracorock-agent')


def parse(raw):
    token = raw.strip()
    if not re.fullmatch(r'DR1\.[A-Za-z0-9_-]{80,1600}', token):
        raise ValueError('Bitte den vollständigen Webcode aus Central einfügen.')
    packed = base64.urlsafe_b64decode(token[4:] + '===')
    host = ipaddress.IPv4Address(packed[:4])
    if not any(host in ipaddress.ip_network(net) for net in
               ['192.168.0.0/16', '172.16.0.0/12', '10.0.0.0/8']):
        raise ValueError('Central benötigt eine private IPv4-Adresse.')
    code = packed[4:20].hex().upper()
    ca = ssl.DER_cert_to_PEM_cert(packed[20:])
    return str(host), code, ca


def status():
    configured = (AGENT/'client.crt').is_file()
    active = configured and subprocess.run(
        ['/usr/bin/systemctl','is-active','--quiet','dracorock-link.service'],
        timeout=5).returncode == 0
    marker=Path('/opt/dracorock-agent/AGENT_VERSION')
    version=marker.read_text().strip() if configured and marker.is_file() else None
    return dict(configured=configured,active=active,agent_version=version)


def pair(raw):
    host, code, ca = parse(raw)
    existing = (AGENT/'client.crt').exists()
    if existing and ssl.PEM_cert_to_DER_cert((AGENT/'ca.crt').read_text()) != ssl.PEM_cert_to_DER_cert(ca):
        raise ValueError('Die bestehende Kopplung gehört zu einer anderen Central-Instanz.')
    ctx = ssl.create_default_context(cadata=ca)
    con = http.client.HTTPSConnection(host,9444,context=ctx,timeout=32)
    try:
        con.connect()
        if not existing and not (AGENT/'client.key').exists():
            install('prepare')
        csr = '' if existing else (AGENT/'client.csr').read_text()
        con.request('POST','/v1/pair',json.dumps(dict(code=code,csr=csr)),
                    {'Content-Type':'application/json'})
        response = con.getresponse()
        if response.status != 200:
            raise ValueError({403:'Webcode ungültig, abgelaufen oder IP nicht freigegeben.',
                              409:'Kopplungsstatus in Central prüfen.',
                              429:'Zu viele Versuche. Bitte später erneut versuchen.'}.get(
                              response.status,'Central hat die Anfrage abgelehnt.'))
        result = json.loads(response.read(8192))
    finally:
        con.close()
    if existing:
        if result.get('probe') is not True:
            raise ValueError('Bestehende Kopplung konnte nicht geprüft werden.')
        return 'Einmalcode und Verbindung geprüft. Zertifikat unverändert.'
    (BASE/'client.crt').write_text(result['cert'])
    (BASE/'ca.crt').write_text(ca)
    install('enable',str(BASE/'client.crt'),str(BASE/'ca.crt'),host)
    return 'Agent eingerichtet. Erste Meldung in Central prüfen.'


def install(*args):
    subprocess.run(['/usr/bin/bash',str(BASE/'install.sh'),*args],check=True,
                   stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=80)


def main():
    import fcntl
    if sys.argv[1:] == ['central-status']:
        return status()
    if sys.argv[1:] != ['central-pair']:
        raise ValueError('Unbekannte Aktion.')
    with open('/run/dracorock-webpair.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        message = pair(sys.stdin.read(1700))
        return dict(message=message,**status())


if __name__ == '__main__':
    os.umask(0o077)
    try:
        print(json.dumps(main()))
    except Exception as exc:
        message = 'Kopplung fehlgeschlagen. Verbindung und Agentendienste prüfen.'
        if type(exc) is ValueError and str(exc).startswith(('Bitte ','Central ','Die bestehende','Webcode ','Kopplungsstatus ','Zu viele ','Bestehende ')):
            message = str(exc)
        print(json.dumps(dict(error=message)))
        sys.exit(1)
