#!/bin/bash
# B20 J6 / J7 move candidate pipeline. usage: build.sh BASE.kicad_pcb OUT_PREFIX   (run from the repository root; tooling staged at tmp/b20t)
set -e -o pipefail
rm -f $2.kicad_pcb
W=tmp/b20t; BASE=$1; O=$2
bash $W/k.sh py $W/dump.py $BASE $O.base.json 2>&1 | grep -v Debug | grep -v '^$' || true
uv run -q --with numpy==2.5.5 python $W/route2.py $O.base.json $W/plan.json $O.routes.json > $O.route.log 2>&1; ! grep -q 'NO ROUTE' $O.route.log
bash $W/k.sh py $W/edit_t.py $BASE $O.kicad_pcb $W/plan.json $O.routes.json 2>&1 | grep -v Debug | grep -v '^$' | tail -1
sha256sum $O.kicad_pcb
