#!/bin/bash
# Robot cyclist: rides every street, three parts at once. robot.sh [outdir]
S=${1:-.}; cd "$(dirname "$0")/.."
for k in 0 1 2; do (J=$(sed "s/PART/$k/;s/OF;/3;/" tools/robot.js); timeout 75 /e/OdenseMapV2/.venv/Scripts/python tools/shot.py - "$J" > "$S/rob$k.txt" 2>&1) & done; wait
/e/OdenseMapV2/.venv/Scripts/python tools/robot.py "$S"
