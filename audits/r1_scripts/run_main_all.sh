#!/bin/sh
# Idempotent driver: choices -> freeze -> OPEN-EVAL for S1..S4 x seeds 0..2.
# Portable: repo root resolved from this script's location; interpreter via $PY or python3.
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
cd "$ROOT" || exit 1
PY=${PY:-python3}
for s in S1 S2 S3 S4; do
  for seed in 0 1 2; do
    if [ -f "results/r1/r1_choices_${s}_seed${seed}.json" ]; then
      echo "$s:$seed choices-exists" >> audits/r1_scripts/main_progress.log
    else
      "$PY" audits/r1_scripts/run_r1.py choices "$s" "$seed" >> audits/r1_scripts/main_choices.log 2>&1
      echo "$s:$seed choices rc=$?" >> audits/r1_scripts/main_progress.log
    fi
    "$PY" audits/r1_scripts/run_r1.py open "$s" "$seed" >> audits/r1_scripts/main_open.log 2>&1
    echo "$s:$seed open rc=$?" >> audits/r1_scripts/main_progress.log
  done
done
echo ALL-DONE >> audits/r1_scripts/main_progress.log
