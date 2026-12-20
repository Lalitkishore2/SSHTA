#!/usr/bin/env bash
set -euo pipefail
mkdir -p out
one(){
  local name=$1 gap=$2 file="out/$1-$2"
  ./driver "configs/$name.json" timed.txt "$gap" "$file" > "$file.log"
  gzip -n -f "$file.csv"
  echo "$name $gap $(tail -1 "$file.log")"
}
export -f one
{
  for n in lp7466 lp7500 lp7500slow lp9600 lp9600slow;do
    for gap in 0 500; do echo "$n $gap"; done
  done
  for n in lp7466 lp7500 lp7500slow lp9600 lp9600slow; do echo "$n 4000";done
} | xargs -n2 -P3 bash -ec 'one "$1" "$2"' _
