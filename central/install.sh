#!/usr/bin/env bash
# Explicit opt-in only. Run from a verified Control release.
set -Eeuo pipefail
umask 077
[[ $EUID == 0 ]] || { echo 'Als root ausführen'; exit 1; }
d=/etc/dracorock-agent
base=$(dirname "$(realpath "$0")")
[[ -f /opt/bedrock-control-pro/VERSION && -f /home/mcserver/minecraft_bedrock/server.properties ]] || { echo 'Lokale Standardinstallation erforderlich'; exit 1; }
case "${1:-}" in
 prepare)
  [[ ! -e $d/client.key && ! -e $d/client.crt ]] || { echo 'Schlüssel bereits vorhanden. Bestehende Identität bleibt erhalten.'; exit 1; }
  getent group dracorock-agent >/dev/null || groupadd --system dracorock-agent
  id dracorock-agent >/dev/null 2>&1 || useradd --system -g dracorock-agent --no-create-home --shell /usr/sbin/nologin dracorock-agent
  install -d -m750 -g dracorock-agent "$d"
  openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -subj /CN=dracorock-agent -keyout "$d/client.key" -out "$d/client.csr"
  echo "Nur $d/client.csr an die Central-Administration übermitteln."
  ;;
 enable)
  [[ $# == 4 ]] || { echo 'enable client.crt ca.crt CENTRAL-IP'; exit 1; }
  python3 -c 'import ipaddress,sys;ipaddress.IPv4Address(sys.argv[1])' "$4"
  openssl verify -purpose sslclient -CAfile "$3" "$2"
  cmp <(openssl x509 -in "$2" -pubkey -noout) <(openssl pkey -in "$d/client.key" -pubout)
  python3 - "$2" "$3" "$4" "$d/client.key" <<'PY'
import socket,ssl,sys
cert,ca,host,key=sys.argv[1:]
ctx=ssl.create_default_context(cafile=ca)
ctx.load_cert_chain(cert,key)
with socket.create_connection((host,9443),timeout=7) as sock:
    with ctx.wrap_socket(sock,server_hostname=host): pass
PY
  install -m644 "$2" "$d/client.crt"
  install -m644 "$3" "$d/ca.crt"
  chown root:dracorock-agent "$d/client.key"
  chmod 640 "$d/client.key"
  echo "$4" > "$d/host"
  chmod 644 "$d/host"
  install -d -m755 /opt/dracorock-agent
  install -m644 "$base"/{collect,send,link,worker}.py /opt/dracorock-agent/
  install -m644 "$base"/dracorock-* /etc/systemd/system/
  systemctl daemon-reload
  systemctl start dracorock-agent.service
  systemctl enable --now dracorock-agent.timer dracorock-commands.socket dracorock-link.service
  systemctl restart dracorock-link.service
  if [[ -f "$base/AGENT_VERSION" ]]; then install -m644 "$base/AGENT_VERSION" /opt/dracorock-agent/AGENT_VERSION; fi
  ;;
 *) echo 'prepare | enable client.crt ca.crt CENTRAL-IP'; exit 2;;
esac
