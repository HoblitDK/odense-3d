#!/bin/bash
# Pictures from given spots. look.sh out_prefix "x n h tx tn th" ...   h and th are metres above ground; local coordinates
O=$1; shift; J=""; for v in "$@"; do set -- $v; [ -n "$J" ] && J="$J;;"
J="$J document.querySelector('#hud').hidden=true;await LOAD($1,-($2));G.bike.x=$1;G.bike.z=-($2);G.W.update($1,-($2));for(let i=0;i<14;i++)G.life.update(.05,G.bike,1);{const g=(x,n)=>G.W.in(x,-n)?G.W.ht(x,-n):G.W.edge.ht(x,-n);G.view($1,g($1,$2)+$3,-($2),$4,g($4,$5)+$6,-($5))}"; done
cd "$(dirname "$0")/.."; timeout 100 /e/OdenseMapV2/.venv/Scripts/python tools/shot.py "$O" "$J" at=a
