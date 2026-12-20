#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=$1
python3 "$here/check.py" "$work" | tee "$work/verified.txt"
if [ ! -e "$here/data" ]; then
  mkdir "$here/data"
  cp -r "$work"/{*.ini,version.txt,hashes.txt,timed.txt,tier*-gap*,verified.txt,sensitivity.csv} "$here/data/"
else
  cmp "$here/data/sensitivity.csv" "$work/sensitivity.csv"
fi
