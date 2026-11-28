#!/bin/bash
# Run one command in the pinned KiCad 10.0.6 linux/amd64 oracle, serialized by
# /tmp/kicad-native.lock. Usage: kicad-native.sh <executable> [args...]
# e.g. kicad-native.sh kicad-cli version | kicad-native.sh python3 scripts/pcb/verify-board-b.py ...
# The repository root is mounted at its own path so ${KIPRJMOD}/../../ model paths resolve.
# Run under the machine heavy guard; do not nest an outer native lock.
set -euo pipefail
IMG=kicad/kicad@sha256:18693567392b80da435f9fa952ce3a3e534c66eb5a6033f5b9c80aa3b19dd3ec
ROOT=$(cd "$(dirname "$0")/../../.." && pwd)
EXTRA=()
for v in ${KICAD_NATIVE_MOUNTS:-}; do EXTRA+=(-v "$v:$v"); done
exec python3 -c 'import fcntl,subprocess,sys
with open("/tmp/kicad-native.lock","a") as lock:
 fcntl.flock(lock.fileno(),fcntl.LOCK_EX)
 raise SystemExit(subprocess.call(sys.argv[1:]))' \
  docker run --rm --platform linux/amd64 --user "$(id -u):$(id -g)" -e HOME=/tmp -e PYTHONHASHSEED=0 \
  -v "$ROOT:$ROOT" "${EXTRA[@]}" -w "$PWD" "$IMG" \
  bash -c 'broadwayd :5 >/dev/null 2>&1 & sleep 1; GDK_BACKEND=broadway BROADWAY_DISPLAY=:5 exec "$@"' kicad-native "$@"
