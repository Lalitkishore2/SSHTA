# Fresh proxy simulations

Two clean executions used new WSL temporary directories and the existing compiled binaries. No previous result file was used as input. See [script](run.sh), [binary and input digests](sha256.txt), [counter checks](checks.txt), [repeat run](repeat.txt) and [raw metrics](proxy.csv). All four DRAMsim3 JSON files matched byte-for-byte between passes. The two legacy runs matched the pre-revision publication archive's JSON and inputs. Only the timed runs are suitable for describing this synthetic stress test.

## Replay from the project root

```powershell
wsl.exe -- bash validation/fresh/memory/run.sh
wsl.exe -- python3 validation/fresh/memory/check.py
```

An optional argument to check.py is the path to the old dist/publication-open-sources/reproducibility.zip for the historical comparison. Replay uses the bundled inputs, local WSL builds in ~/DRAMsim3 and ~/gem5, and the latter's test-progs x86 hello executable. The replay saves new data to the temporary directory it prints, leaving these results unchanged.

## SSHTA Table II

[DRAMsim3 transaction parser](https://github.com/umd-memsys/DRAMsim3/blob/29817593b3389f1337235d63cac515024ab8fd6e/src/common.cc#L39) requires address, operation and decimal arrival cycle. The [trace driver](https://github.com/umd-memsys/DRAMsim3/blob/29817593b3389f1337235d63cac515024ab8fd6e/src/cpu.cc#L78) uses formatted extraction and checks EOF without rejecting a malformed record. The old file contains 70,158 reads and 29,842 writes but no timestamps. Its 99,967 read and zero write responses invalidate the old power, latency and 308.332 GB/s request accounting as evidence for the intended workload.

The corrected input appends the zero-based row index as a synthetic arrival cycle, preserving each address, operation and order. This is an explicit saturated scenario. Arrival times cannot be recovered from the two-field input. Both models use one 128-bit LPDDR4 channel, BL16, tCK 0.83 ns, 100,000 clocks with no drain. The capacities in the proxy files are 8,192 and 32,768 MiB. The proposed devices differ. Their exact interface rates of 153.60 and 120.00 GB/s follow from MT/s times 128 divided by 8,000. The paper's 120 and 85 GB/s sustained targets remain assumptions.

| Proxy | Legacy cycles / W, rejected | Timed cycles / W | Timed read / write responses |
|---|---:|---:|---:|
| Tier 2 | 38.67 / 2.05 | 1030.13 / 2.86 | 6056 / 2656 |
| Tier 3 | 39.60 / 3.17 | 1191.28 / 5.15 | 8183 / 3552 |

Read latency covers controller admission through response and excludes backpressure before admission. Writes may be acknowledged before DRAM commands issue. The two windows complete different prefixes. Power is modeled mean power over the run, including background components. The checks independently sum read latency histograms and energy components. Addresses are on a 64 B grid while the simulator counts 256 B per transaction, so its bandwidth counter is not a physical throughput measurement. These experiments establish neither LPDDR5X nor HBM4 behavior. The SSHTA-X benchmark uses its own model.

## SSHTA Table III and SSHTA-X Table VIII

gem5 v25.1.0.1, X86 SE, nominal 3 GHz TimingSimpleCPU (333 ticks per clock), SystemXBar, two DDR4-2400 proxies. Both fresh tests completed 5701 instructions at tick 382007277. Range 1 accounted for 65455 B read and 7160 B written. Combined I/D crossbar traffic of 72615 B independently accounts for every byte on its port. Range 2 had zero traffic. The simulator suppresses zero byte counters. The [configuration](gem5out/config.ini) maps [0, 512 MiB) and [512 MiB, 2560 MiB). Use AddrRange(start='512MB', size='2GB') for the second range. Two positional arguments would set the end rather than the size. The log warns of proxy device capacities exceeding the mapped regions. This test establishes only first-range routing for one workload, with no contention or boundary coverage.
