# SSHTA target timing scenarios

The three-tier study uses five LPDDR5 configurations at three arrival gaps. The 15 rows of results.csv come from 100,000 logical requests each. Two callbacks account for each 64-byte request. The LPDDR4 proxies in ../../fresh/memory are separate experiments. The higher-rate scenarios adapt simulator timing presets and have no device trace calibration.

From this directory, run python -B verify.py on a disposable copy to regenerate results.csv from the recorded callbacks. The replay.sh script needs Git, CMake, a C++20 compiler and internet access to rebuild the pinned Ramulator source. It verifies the output and compressed event hashes. The companion calibration/fit.py script evaluates held-out request order and writes fit.csv. That fit measures simulator agreement only.
