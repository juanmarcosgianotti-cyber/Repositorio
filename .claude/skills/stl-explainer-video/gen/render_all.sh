#!/bin/bash
# Render every shot of a recipe at final quality.  Usage: render_all.sh RECIPE_DIR WORK_DIR [samples] [pct]
# About 13 s/frame (use), 10 s/frame (print), 8 s/frame (hero) on 4 vCPU at 60 % / 14 samples: ~50 min for 12 s.
set -e
cd "$1"; export WORK_DIR="$2"; mkdir -p "$WORK_DIR"
VENV=${VENV:-$HOME/.hip/venv}
G="$(dirname "$(readlink -f "$0")")/gscene.py"
for s in $(python3 -c "import json;print(' '.join(json.load(open('recipe.json'))['shots']))"); do
  nice "$VENV/bin/python" "$G" recipe.json --shot "$s" --samples "${3:-14}" --pct "${4:-60}" --out "$WORK_DIR/frames" > "$WORK_DIR/render_$s.log" 2>&1
  echo "$s exit $?"
done
echo ALLDONE
