#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
echo "Isolated rerun in $work"
cd "$work"
git clone --no-checkout https://github.com/CMU-SAFARI/ramulator2.git
cd ramulator2
git checkout --detach 7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da
cmake -S . -B build -DRAMULATOR_PYTHON_BINDINGS=OFF -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" > build.log 2>&1
cmake --build build -j3 >> build.log 2>&1
test "$(git -C ext/fmt rev-parse HEAD)" = e69e5f977d458f2650bb346dadf2ad30c5320281
test "$(git -C ext/yaml-cpp rev-parse HEAD)" = 56e3bb550c91fd7005566f19c079cb7a503223cf
cp "$here"/{driver.cpp,config.py,sweep.sh,timed.txt,verify.py} .
echo "0aac0fe01bcf2715220b6910611ac8097b61ba115bb6760327b1cd9549d80832  timed.txt" | sha256sum -c -
g++ -std=c++20 -O2 -Isrc -Iext/fmt/include -Iext/yaml-cpp/include driver.cpp -L. -Wl,-rpath,. -lramulator -o driver
PYTHONPATH=python python3 config.py
bash sweep.sh
python3 verify.py | tee verified.txt
cmp results.csv "$here/results.csv"
sha256sum -c "$here/events.sha256"
echo "Replay summary and raw files match."
