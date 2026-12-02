#!/bin/bash
# usage: drc.sh board.kicad_pcb stage_dir -> stage_dir/drc.json (refill + schematic parity, authored project)
set -e
S=$2
[[ "$S" =~ ^tmp/b20ts[a-zA-Z0-9._-]*$ ]] || { echo 'expected a stage directly under tmp/b20ts*' >&2; exit 2; }
[[ ! -L tmp ]] || exit 2
mkdir -p tmp
# A fresh directory prevents old reports and source aliases from being reused.
mkdir "$S"
cp "$1" "$S/board-b20-draft.kicad_pcb"
for f in board-b20-draft.kicad_pro board-b20-draft.kicad_sch fp-lib-table sym-lib-table; do
    cp "boards/board-b20-draft/$f" "$S/"
done
IMG=kicad/kicad@sha256:18693567392b80da435f9fa952ce3a3e534c66eb5a6033f5b9c80aa3b19dd3ec
docker run --rm --platform linux/amd64 --cpus 2 --user 0 -v "$PWD":"$PWD" -w "$PWD" --entrypoint /bin/bash $IMG -c 'broadwayd :5 >/dev/null 2>&1 & sleep 1; GDK_BACKEND=broadway BROADWAY_DISPLAY=:5 exec kicad-cli "$@"' kicad-cli pcb drc --refill-zones --save-board --schematic-parity --format json --severity-all -o $S/drc.json $S/board-b20-draft.kicad_pcb > "$S/drc.log" 2>&1
python3 - $S/drc.json <<'PY'
import json,collections,sys
r=json.load(open(sys.argv[1]))
print('violations',len(r['violations']),'unconnected',len(r['unconnected_items']),'parity',len(r['schematic_parity']))
print(collections.Counter((v['severity'],v['type']) for v in r['violations']))
for v in r['violations'][:80]:
    if v['type']!='lib_footprint_mismatch': print(v['type'],v['severity'],[ (i['description'][:70],i['pos']) for i in v['items']])
for v in r['unconnected_items'][:30]: print('UNC',[(i['description'][:60],i['pos']) for i in v['items']])
for v in r['schematic_parity'][:20]: print('PAR',v['type'],[i['description'][:80] for i in v['items']])
PY
