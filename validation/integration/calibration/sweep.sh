#!/bin/bash
# Invoke with the build directory from ../memory/replay.sh as argument.
set -eu
base=$(cd "$(dirname "$0")" && pwd)
source_dir=$(realpath "$1")
work=$(mktemp -d)
cd "$work"
cp "$source_dir"/{driver,libramulator.so} .
cp -r "$base/../memory/configs" .
mkdir -p train/out test/out
cp "$base/../memory/timed.txt" train/
python3 - <<'PY'
import random
lines=open("train/timed.txt").read().splitlines()
random.Random(1729).shuffle(lines)
with open("test/timed.txt","w") as f:
 for i,line in enumerate(lines):print(*line.split()[:2],i,file=f)
PY
for n in lp7500 lp9600;do
 scale=1
 if [[ $n == hbm4 ]];then scale=8;fi
 for group in train test;do
  gaps="16000 6400"
  if [[ $group == test ]];then gaps="8000 5000 4000";fi
  for g in $gaps;do
   gap=$((g/scale))
   file="$group/out/$n-$gap"
   ./driver "configs/$n.json" "$group/timed.txt" "$gap" "$file" > "$file.log"
   gzip -n "$file.csv"
   echo "$file $(tail -1 "$file.log")"
  done
 done
done
cp -r train test "$base/"
