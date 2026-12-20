#!/usr/bin/env bash
set -euo pipefail
cd "$1"
for gap in 1 8 10 12 16 32 64; do
  awk -v gap="$gap" '{print $1,$2,$3*gap} END{print "0x0 READ 999999999"}' timed.txt > cli.txt
  for t in 2 3; do
    n="tier$t-gap$gap"
    mkdir -p "$n/cli"
    cycles=$(awk '/^num_cycles /{print $3}' "$n/dramsim3.txt")
    ~/DRAMsim3/build/dramsim3main *tier"$t"*.ini -c "$cycles" -t cli.txt -o "$n/cli" > "$n/cli/run.log" 2>&1
    cmp "$n/cli/dramsim3.json" "$n/dramsim3.json"
    echo "$n  CLI and API JSON match byte-for-byte"
  done
done
