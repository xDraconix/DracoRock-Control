#!/usr/bin/env bash
set -Eeuo pipefail
[[ $EUID -eq 0 ]] || { echo 'Bitte als root ausführen.' >&2; exit 1; }
apt-get update
  apt-get install -y --no-install-recommends python3-venv python3-dev build-essential clang
  python3 -m venv /opt/dracorock-chunks
  /opt/dracorock-chunks/bin/python -I -m pip install --no-deps --require-hashes -r /dev/stdin <<'REQ'
amulet-leveldb==1.0.7 --hash=sha256:efa2361225f4092016b6250c84b62f6220d89a6f2c78db94cd7ae798866e7d3e
REQ
  /opt/dracorock-chunks/bin/python -I -c 'from leveldb import LevelDB'
