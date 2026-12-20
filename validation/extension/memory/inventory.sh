#!/usr/bin/env bash
set -eu
here=$(cd "$(dirname "$0")" && pwd)
d=${DRAMSIM3_HOME:-$HOME/DRAMsim3}
g=${GEM5_HOME:-$HOME/gem5}
echo 'DRAMsim3 revision, protocol registry and candidate files'
git -C "$d" rev-parse HEAD
grep -E '"(LPDDR|HBM)' "$d/src/configuration.cc"
shopt -s nullglob
configs=("$d"/configs/{LPDDR*,LPCAMM*,HBM*}.ini)
if [ "${#configs[@]}" -gt 0 ]; then
    grep '^protocol' "${configs[@]}"
fi
echo 'gem5 revision and protocol classes'
git -C "$g" rev-parse HEAD
grep -E '^class .*(HBM|LPDDR)' "$g/src/mem/DRAMInterface.py"
model="$here/../../../SSHTA-X/memory/hbm4_model.py"
if [ -f "$model" ]; then
    echo 'Standalone model source'
    grep -n -E 'JESD|pseudo_channels|channel_queue_len|0x[Ff]' "$model"
else
    echo 'Skipping the standalone SSHTA-X model, which is distributed separately.'
fi
echo 'Input differences'
diff "$here"/data/*.ini || test $? -eq 1
