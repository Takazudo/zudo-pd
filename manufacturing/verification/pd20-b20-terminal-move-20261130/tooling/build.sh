#!/bin/bash
# Run from the repository root with tooling staged at tmp/b20t.
# Usage: build.sh BASE.kicad_pcb tmp/b20t/UNUSED_PREFIX
set -euo pipefail
W=tmp/b20t
BASE=$1
O=$2
[[ ! -L tmp && ! -L "$W" && "$O" =~ ^tmp/b20t/[a-zA-Z0-9_-]+$ ]] || exit 2
for suffix in kicad_pcb base.json routes.json route.log dump.log edit.log; do
    if [[ -e "$O.$suffix" || -L "$O.$suffix" ]]; then
        echo "Output already exists: $O.$suffix" >&2
        exit 2
    fi
done
bash "$W/k.sh" py "$W/dump.py" "$BASE" "$O.base.json" > "$O.dump.log" 2>&1
uv run -q --with numpy==2.5.5 python "$W/route2.py" "$O.base.json" "$W/plan.json" "$O.routes.json" > "$O.route.log" 2>&1
if grep -q 'NO ROUTE' "$O.route.log"; then
    echo "Incomplete route: $O.route.log" >&2
    exit 1
fi
bash "$W/k.sh" py "$W/edit_t.py" "$BASE" "$O.kicad_pcb" "$W/plan.json" "$O.routes.json" > "$O.edit.log" 2>&1
sha256sum "$O.kicad_pcb"
