#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
cd "$work"
mkdir -p inputs gem5out
d=${DRAMSIM3_HOME:-$HOME/DRAMsim3}
g=${GEM5_HOME:-$HOME/gem5}
if [ -f "$here/inputs/random.txt" ]; then
  cp "$here"/inputs/{*.ini,random.txt,ssha_super_apu.py} inputs/
else
  cp "$d"/configs/*SSHTA.ini "$d"/traces/random.txt "$g"/configs/SSHTA/ssha_super_apu.py inputs/
fi
git -C "$g" rev-parse HEAD > gem5out/commit.txt
git -C "$d" rev-parse HEAD > inputs/commit.txt

sha256sum "$g"/build/X86/gem5.opt "$g"/tests/test-progs/hello/bin/x86/linux/hello "$d"/build/dramsim3main "$d"/libdramsim3.so inputs/* > sha256.txt
awk 'NF!=2 || ($2!="READ" && $2!="WRITE") {exit 1} {print $1,$2,NR-1}' inputs/random.txt > inputs/timed.txt
for tier in 2 3; do
  for test in legacy timed; do
    out="dram$tier-$test"
    mkdir "$out"
    trace=inputs/random.txt
    if [ "$test" = timed ]; then trace=inputs/timed.txt; fi
    "$d"/build/dramsim3main inputs/*tier"$tier"*.ini -c 100000 -o "$out" -t "$trace" > "$out/run.log" 2>&1
    grep -E 'average_(power|read_latency|bandwidth)|num_(reads|writes)_done' "$out"/dramsim3.txt
  done
done
(cd "$g"; build/X86/gem5.opt -d "$work/gem5out" "$work/inputs/ssha_super_apu.py") > gem5out/run.log 2>&1
tail -5 gem5out/run.log
grep -E '^simTicks |^simInsts |dram.bytes(Read|Written)::total' gem5out/stats.txt
printf 'Isolated directory %s\n' "$work"
if [ -f "$here/gem5out/stats.txt" ]; then
  for f in dram*-*/dramsim3.json; do cmp "$f" "$here/$f"; done
  echo "All four DRAMsim3 outputs match byte-for-byte."
  cp "$here/check.py" ./
  python3 check.py
else
  cp -r inputs gem5out dram*-* sha256.txt "$here/"
fi
