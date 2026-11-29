#!/bin/bash
# B20 upper-edge extension pipeline. usage: [BASE=base.kicad_pcb] build.sh DELTA
# BASE is the pre-edit main PCB (sha256 b4de1f6b...); default tmp/b20x/base.kicad_pcb. Run from tmp/b20x (see README).
set -e -o pipefail
cd "$(dirname "$0")/../.."
D=${1:-10}; W=tmp/b20x; K=$W/k.sh
prune() {  # $1 board; prune non-GND dangling copper until none
  prev=-1
  for i in $(seq 1 40); do
    $W/drc.sh $1 tmp/b20s > $W/drc-last.txt 2>&1
    n=$(python3 -c "import json;r=json.load(open('tmp/b20s/drc.json'));print(sum(1 for v in r['violations'] if v['type'] in ('track_dangling','via_dangling') and not any('[GND]' in i['description'] for i in v['items'])))")
    echo "prune pass $i dangling $n"
    [ "$n" = "0" ] && break
    [ "$n" = "$prev" ] && break  # remaining stubs are deliberately kept (see prune-log)
    prev=$n
    $K py $W/prune_step.py $1 $1 tmp/b20s/drc.json $W/prune-log.json 2>&1 | grep -E "Error|Trace" || true
  done
}
$K py $W/edit.py ${BASE:-$W/base.kicad_pcb} $W/e1.kicad_pcb $W/placed-$D.json $D $W/rmvias-$D.json 2>&1 | grep -v Debug | grep -v '^$' | tail -2
rm -f $W/prune-log.json
prune $W/e1.kicad_pcb
cp $W/prune-log.json $W/prune-log-pre.json
$K py $W/dump.py $W/e1.kicad_pcb $W/e1.json 2>&1 | grep -v Debug | grep -v '^$' || true
uv run -q --python 3.12 --with shapely --with numpy --with scipy python $W/route_x.py $W/e1.json $D $W/routes.json > $W/route.log 2>&1
tail -1 $W/route.log
$K py $W/apply_x.py $W/e1.kicad_pcb $W/work.kicad_pcb $W/routes.json 2>&1 | grep -v Debug | grep -v '^$' | tail -1
$K py $W/deltracks.py $W/work.kicad_pcb $W/work.kicad_pcb $W/deltracks.json 2>&1 | grep deleted
rm -f $W/prune-log.json
prune $W/work.kicad_pcb
cat $W/drc-last.txt | head -40
