#!/bin/bash
# Publish: source on main, the playable site as one commit on gh-pages (no growing history). publish.sh [folder], web when left out
set -e; cd "$(dirname "$0")/.."; grep -q "id=\"stamp\"" "${1:-web}/index.html" || { echo "run tools/stamp.py first"; exit 1; }; git push -u origin HEAD:main
W=$(mktemp -d); cp -r "${1:-web}"/. "$W/"; G="$(git config user.name)"; M="$(git config user.email)"; U="$(git remote get-url origin)"
cd "$W"; git init -qb gh-pages; git config user.name "$G"; git config user.email "$M"; git config core.autocrlf false; git add -A; git commit -qm "Playable version $(date +%F)"; git push -fq "$U" gh-pages; cd /; rm -rf "$W"
