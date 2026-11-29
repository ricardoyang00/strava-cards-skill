#!/usr/bin/env bash
# Rebuilds every example in this folder from mock data.
# Usage: bash build_examples.sh [--chrome /path/to/chrome]
set -euo pipefail
cd "$(dirname "$0")"
S=../scripts
CHROME=("$@")
TMP=$(mktemp -d)

slides () {  # name, then build_slides flags
  local name=$1; shift
  python $S/build_slides.py "$TMP/$name.json" --out "$TMP/$name.html" --copy "$name/copy.json" --today 2026-11-29 "$@"
  rm -f "$name"/slide_*.png
  python $S/render.py "$TMP/$name.html" --out-dir "$name" --prefix slide "${CHROME[@]}" > /dev/null
}

for p in cyclist runner swimmer hiker multisport; do
  python make_mock_data.py "$p" "$p/activities.csv"
done

python $S/stats.py cyclist/activities.csv    --out "$TMP/cyclist.json" --year 2026 --sport Ride
python $S/stats.py runner/activities.csv     --out "$TMP/runner.json"  --year 2026 --sport Run
python $S/stats.py swimmer/activities.csv    --out "$TMP/swimmer.json" --year 2026 --sport Swim
python $S/stats.py hiker/activities.csv      --out "$TMP/hiker.json"   --sport Hike
python $S/stats.py multisport/activities.csv --out "$TMP/multisport.json" --sport all \
    --place 2026-07-10 2026-07-31 "Summer trip" --default-place Home

slides cyclist    --handle "@mock.cyclist"
slides runner     --handle "@mock.runner"  --theme sunset
slides swimmer    --handle "@mock.swimmer" --theme midnight
slides hiker      --handle "@mock.hiker"   --theme forest --units imperial
slides multisport --handle "@mock.athlete" --theme light --units imperial
echo "Done."
