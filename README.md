# SSHTA

SSHTA studies a three-tier memory hierarchy for integrated APUs. The experiments separate bitcell behavior, controller load and the cost of moving pages. These are pre-silicon results.

**Review 15** · [Two-column PDF](SSHTA_IEEE_Paper.pdf) · [Editable Word manuscript](SSHTA_IEEE_Paper.docx) · [Markdown and figures](SSHTA_Paper.md) · [Reproduction package](reproducibility.zip)

## Check the paper

Use Python 3.12 with NumPy 2.3.5. In a fresh checkout run the following from the repository root.

~~~text
python -B verify_release.py
python -B verify_release.py --full
~~~

The first command verifies the release hashes, ZIP contents, bitcell checks, MOST trace results and proxy counters. The second also rebuilds the tables from 15 Ramulator timing scenarios, held-out calibration points and 14 DRAMsim3 load settings. It uses scratch space so the retained tables stay unchanged. The ZIP is a compact copy of the manuscript, runnable inputs, scripts and evidence. Run the same commands in a newly extracted directory. The complete LTspice waveform files and earlier exploratory runs remain in the Git checkout.

## Evidence by experiment

| Experiment | Files | Interpretation |
| --- | --- | --- |
| 14T read, write and retention | [Netlists and schematic](simulations/rdss/netlists) · [Measurements](validation/fresh/circuit) | Read delay rose from 59.018 ps at 25 °C to 78.899 ps at 110 °C. |
| MOST | [Policy implementation and sanity checks](validation/baseline_reproduction/most) · [Trace results](validation/fresh/system/most) | The cost of copying a page changes the latency comparison. |
| DRAMsim3 and gem5 | [Proxy runs](validation/fresh/memory) · [Offered-load sweep](validation/extension/memory) | The LPDDR4 proxy and short gem5 test have different purposes. |
| LPDDR5 timing scenarios | [Configurations, callbacks and replay](validation/integration/memory) · [Held-out fit](validation/integration/calibration/fit.csv) | The fit measures agreement with simulator outputs. No device traces were used. |

For new circuit runs, set PTM_MODEL to a separately obtained 45 nm HP model and LTSPICE_BIN to the LTspice executable. Run the schematic from a disposable checkout.

~~~text
python -B simulations/rdss/run_sram_spice.py --schematic --output-dir waveform-replay
~~~

The reference used LTspice file version 26.0.2.1. For memory replay with built Linux checkouts, set DRAMSIM3_HOME and GEM5_HOME, then run bash validation/fresh/memory/run.sh. The tested revisions were DRAMsim3 29817593b3389f1337235d63cac515024ab8fd6e and gem5 c8222cc67a399bfc01e8658dd14b30d5bfd634f9. The Ramulator replay script pins its source separately.

[Release checksums](SHA256SUMS) cover the current release. Historical audit notes, rendered pages and exploratory files outside that list describe earlier revisions. The measurements support the scope stated in the paper. They do not establish product performance, publication acceptance or hardware calibration.

