#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
src=${1:-"$here/../../fresh/memory/inputs"}
work=$(mktemp -d)
d=$HOME/DRAMsim3
echo "$work"
cp "$src"/{*.ini,timed.txt} "$work"
cd "$work"
git -C "$d" rev-parse HEAD > version.txt
sha256sum timed.txt *.ini "$d/libdramsim3.so" "$d/build/dramsim3main" > hashes.txt
g++ -O3 -std=c++17 -I"$d/src" -I"$d/ext/headers" "$here/replay.cc" -L"$d" -Wl,-rpath,"$d" -ldramsim3 -o replay
for gap in 1 8 10 12 16 32 64; do
  for t in 2 3; do
    n="tier$t-gap$gap"
    mkdir "$n"
    ./replay timed.txt *tier"$t"*.ini "$n" "$gap" > "$n/run.log" 2>&1 || { tail "$n/run.log"; exit 1; }
    tail -1 "$n/run.log"
    gzip -n "$n/events.csv"
  done
done
bash "$here/cli.sh" "$work"
bash "$here/validate.sh" "$work"
