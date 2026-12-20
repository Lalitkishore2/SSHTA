# Load sensitivity with equal response counts

The two LPDDR4 proxies show substantial queueing under the highest offered load. All 14 runs returned all 70,158 reads and acknowledged all 29,842 writes. The command-line executable and an independently compiled driver using the same DRAMsim3 library produced **byte-identical JSON at every point**. This tests replay and accounting within one simulator.

## What the installations support

The [local inventory](support.txt) shows LPDDR4 and HBM2 as the newest respective families registered in this DRAMsim3 build. The two SSHTA configurations both specify LPDDR4. Only channel capacity differs, with 8,192 MiB for Tier 2 and 32,768 MiB for Tier 3. Both use one 128-bit channel, burst length 16 and 0.83 ns per clock. Local gem5 classes include LPDDR5 up to 6400 MT/s. None of these corresponds to the requested LPDDR5X-7500, LPDDR5X-9600 or HBM4 device. The standalone SSHTA-X hbm4_model.py uses 16 pseudo-channels, gives the wrong specification identifier and reads queue lengths that never change. It supplies no measured calibration. A target-specific protocol and timing implementation would still need validation against device-specific measurements for matched traffic and operating conditions.

## Full trace versus fixed window

The earlier 100,000-clock stress test ended before the entire trace was admitted. Here both proxies receive the **same 100,000 ordered records** at each load. The requested spacing is in proxy clocks. The first and second values in each pair refer to Tier 2 and Tier 3 respectively. Absolute time in clocks is comparable because the clock periods are identical.

| Gap | Mean controller read latency (cycles) | Mean read wait before admission (cycles) | Mean modeled power (W) |
|---:|---:|---:|---:|
| 1 | 1030.86 / 1201.77 | 528932.21 / 374428.76 | 2.843 / 5.155 |
| 8 | 1025.71 / 1194.60 | 178701.50 / 24325.77 | 2.845 / 5.156 |
| 10 | 1025.02 / 137.07 | 79441.28 / 0 | 2.837 / 4.668 |
| 12 | 472.21 / 98.91 | 26.53 / 0 | 2.766 / 4.207 |
| 16 | 140.23 / 80.93 | 0 / 0 | 2.200 / 3.632 |
| 32 | 87.92 / 70.22 | 0 / 0 | 1.339 / 2.773 |
| 64 | 73.76 / 65.55 | 0 / 0 | 0.909 / 2.341 |

At one request per clock, controller-only latency appears lower for Tier 2. Counting the trace backlog reverses this comparison. Mean arrival-to-read-response times were 529,963.07 and 375,630.53 cycles. At gaps of at least 16 clocks, neither proxy incurred any preadmission wait for reads. These results depend on the offered schedule, single in-order source, address pattern and simulated capacity. They cannot rank LPDDR5X products or establish sustained bandwidth. The addresses retain the original 64-byte grid even though a proxy burst spans 256 bytes.

## How the counters were checked

- The [library driver](replay.cc) uses the same tick-before-offer convention as the shipped executable. For record i and gap g, the trace arrival is i × g. The corresponding controller clock is 1 + i × g. The driver offers at most one request per clock, retries on backpressure and stops after the final callback. CLI runs use the same stop clock plus an unissued far-future sentinel record to avoid parsing past the last line.
- Callbacks are matched by operation and address. Simultaneous requests with identical keys use FIFO matching. All means are invariant to permutations within a key because the same number of admissions and responses is included. No individual tail latency is inferred. Admission minus scheduled arrival includes head-of-line blocking. Response minus admission gives the controller read latency.
- The [checker](check.py) recomputes response means from the compressed event streams, checks the read histograms, sums modeled energy components and divides by run duration. The termination condition counts write acknowledgments. Buffered writes can remain, and merged transactions may share commands. These numbers do not establish completion of all physical writes.
- [Exact values and JSON hashes](data/sensitivity.csv) and [verification output](data/verified.txt) accompany the raw files. The two drivers share the same library and do not provide independent device validation.

## Reproduction from the project root in PowerShell

```powershell
wsl.exe -- bash validation/extension/memory/inventory.sh
wsl.exe -- bash validation/extension/memory/sweep.sh validation/extension/memory/data
wsl.exe -- python3 validation/extension/memory/check.py validation/extension/memory/data
```

The sweep uses the WSL DRAMsim3 tree at ~/DRAMsim3, g++, gzip and Python 3. It creates an isolated temporary directory, prints its path and compares the newly generated summary against the bundled CSV. Simulator and input hashes are recorded in [hashes.txt](data/hashes.txt). The CLI and library use the same installed DRAMsim3 revision, recorded in [version.txt](data/version.txt).
