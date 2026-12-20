# SSHTA: A Three-Tier Hybrid Memory Architecture for High-Bandwidth Integrated APU Systems

**D. Manoj Kumar, S V Lalitkishore, Surisetti Yagnesh**  
*Department of Electronics and Communication Engineering, SRM Institute of Science and Technology - Ramapuram, Chennai, India*  
*Emails: manojkud1@srmist.edu.in, sk0779@srmist.edu.in, sy0048@srmist.edu.in*

---

### Abstract
In integrated processors, page migration can cost more time than faster memory saves. We evaluate a proof of concept, the **Sleepy-Stack Hybrid Tiered Architecture (SSHTA)**. Tier 1 is a proposed 128 MiB 3D-stacked SRAM cache with a 14-transistor read-decoupled sleepy-stack (`14T-RDSS`) cell. Tier 2 uses 16 GiB of soldered 128-bit LPDDR5X-9600 (`153.60 GB/s` peak, `120.00 GB/s` target). Its saturated LPDDR4 proxy averaged `1,030.13 cycles` per read and `2.86 W`. Tier 3 uses modular `LPCAMM2` (`JESD318`) LPDDR5X-7500 (`120.00 GB/s` peak, `85.00 GB/s` target, `32–64 GiB`). Its LPDDR4 proxy averaged `1,191.28 cycles` per read and `5.15 W` under saturation. In LTspice 26.0.2 with ideal biases (`45nm_HP.pm`, `10 fF`, `1.0 V`, `SLEEP=VDD`, `SLEEP_B=0`), `14T-RDSS` passed read and write checks at five temperatures (`25–110°C`). Cell read-1 delay was **59.02–78.90 ps**. Hold and read static noise margins matched at **342.0 mV** (`1.0 V`) and **138.0 mV** (`0.40 V`) at `25°C`. The read margin was `142.0 mV` for `6T` at `1.0 V`. Active standby currents of **7.93/11.28 nA** (`Q=0/1`, `25°C`) and **35.38/51.18 nA** (`110°C`) fell below the `6T` values (`9.30/42.93 nA`) only when storing zero. Readback after a `1 µs` droop passed at **0.30 V**, the lowest voltage tested. The storage voltage difference decayed during sleep at `110°C`, leaving Vmin and yield undetermined. A `gem5` boundary test read and wrote 256 B per DDR4 proxy range. A seed-43 replay of MOST averaged `49.20 ns` without copy stalls. With seed 42, mean latency rose from `48.91 ns` to **320.41 ns** at `5.0 µs` per copy in either direction and to `4,784.82 ns` with limited capacity. Device calibration remains open.

**Index Terms—** Heterogeneous Memory Hierarchy, Hybrid Memory Systems, Sleepy-Stack SRAM, Read-Decoupled Bitcell, LPDDR5X, LPCAMM2, Dynamic Page Tiering, MOST Policy.

---

## I. INTRODUCTION
Client processors integrate CPUs, GPUs and neural processing units (NPUs) [12], [21]. We consider workloads in which CPU threads need low-latency random access, graphics require more than `150 GB/s` of sustained bandwidth, and local models occupy tens of gigabytes. These assumptions motivate our design. Singh [11] models how memory bandwidth limits large language model (LLM) decoding.

Accelerators can use 256-bit or 384-bit graphics memory buses or wide High Bandwidth Memory (HBM) stacks. In client systems, fixed LPDDR5 can offer high bandwidth while limiting upgrades. The Apple Ultra systems in Table V reach `800–819 GB/s`. A laptop with replaceable dual-channel DDR5-5600 SO-DIMMs peaks at `89.6 GB/s` (`5600 × 128 ÷ 8,000`). We call this tension between bandwidth and upgradeability the *Integrated Graphics Paradox*.

Commercial processors use 3D-stacked SRAM cache dies [13], [22]. For modular capacity we consider a low-power Compression Attached Memory Module 2 (`LPCAMM2`) in the JEDEC `JESD318` family [10]. A replaceable LPDDR5X module provides a 128-bit aggregate interface [9], [23]. Prior work addresses heterogeneous memory placement [6], GPU address translation [7] and page classification [8]. SSHTA combines these concerns with a separate bitcell study.

We evaluate the **Sleepy-Stack Hybrid Tiered Architecture (SSHTA)** as a proof of concept. The model assigns each tier a distinct role.
- **Tier 1 (3D-stacked SRAM cache).** We propose a 128 MiB vertically stacked SRAM die with a 14-transistor read-decoupled sleepy-stack (`14T-RDSS`) bitcell inspired by sleepy-stack logic [1]. A separate read buffer isolates the latch from bitline discharge [3]. We simulate the cell with series PMOS headers and partial NMOS sleep bypasses in active standby at `25°C` and `110°C`. Banking, peripheral circuits, bitcell layout and area, ECC and 3D thermal packaging remain open.
- **Tier 2 (soldered DRAM).** A 16 GiB soldered 128-bit LPDDR5X-9600 array serves GPU render targets and active tensors. Its theoretical peak is `153.60 GB/s`. Sustaining `120.00 GB/s` would require `78.125%` bus efficiency.
- **Tier 3 (modular DRAM).** Socketed 128-bit JEDEC `LPCAMM2` [9], [10], [23] with LPDDR5X-7500 peaks at `120.00 GB/s`. We assume `85.00 GB/s` at `70.833%` efficiency and propose 32 GiB to 64 GiB for infrequently accessed heaps and LLM weights.

Our **Mirror-Optimized Storage Tiering (MOST)** policy models how the operating system moves 4 KiB pages between Tiers 2 and 3. It uses Page Access Counting (PAC) for promotion and least recently used (LRU) eviction.

We make four contributions.
1. **Nominal 45 nm bitcell characterization.** We simulate the predictive model [17], [18] (`45nm_HP.pm`) in LTspice 26.0.2 with ideal voltage/PWL biases. Cell read-1 delay spans `59.02–78.90 ps` at five temperatures (`25, 50, 75, 90, 110°C`, `10 fF`, `1.0 V`, `SLEEP=VDD`, `SLEEP_B=0`). Split-loop hold and read SNM [2], [19] agree at `25°C`, reaching `342.0 mV` at `1.0 V` and `138.0 mV` at `0.40 V`. Active standby currents (`7.93/11.28 nA` at `25°C`, `35.38/51.18 nA` at `110°C`) show no consistent advantage over `6T` across stored states. Readback after a `1 µs` droop succeeds down to `0.30 V` despite decay during sleep at `110°C`.
2. **Interface limits and proxy timing.** We calculate 128-bit LPDDR5X-9600 (`153.60 GB/s`) and LPDDR5X-7500 (`120.00 GB/s`) peaks, estimate sustained rates and simulate saturated LPDDR4 read latency and power in DRAMSim3 [16].
3. **Crossbar routing.** We test access to both disjoint controller ranges in `gem5` v25.1 [14] using an x86 `TimingSimpleCPU` and DDR4-2400 proxies.
4. **Migration cost.** On a skewed 10,000-request trace, MOST averages `49.20 ns` (`-38.51%`) without copy stalls. In separate runs, charging `5.0 µs` per migration raises effective latency to `320.41 ns` with unlimited capacity and `4,784.82 ns` with a capacity limit. These costs motivate the promotion criterion in `SSHTA-X`.

---

## II. BACKGROUND AND MOTIVATION

### A. Memory Contention in Heterogeneous APUs
The integrated processor in [12], [21] motivates our shared-controller scenario. A 128-bit DDR5-5600 interface has an `89.6 GB/s` theoretical peak. Concurrent CPU, GPU and NPU requests can compete for service, depending on locality and scheduling. We investigate a split between near-package memory and bulk capacity, drawing on the heterogeneous placement problem in [6].

### B. SRAM Read Stability and Sleepy-Stack Leakage
In a conventional 6-transistor (`6T`) cell, asserting `WL` connects the latch to precharged `BL` and `BLB`. The voltage divider on the low node can reduce read static noise margin (`RSNM`) relative to hold SNM (`HSNM`) [2], [20]. Separate read ports appear in `8T` arrays [3], [4] and in the nine-transistor example in the review by Gul et al. [20]. Zhao et al. [5] also study a nine-transistor cell. The two-transistor buffer in our model isolates the latch during reads. In our simulations, `RSNM` and `HSNM` were equal for the isolated read port. We also examine standby current at elevated temperatures. We treat `85–110°C` as a design concern. Actual die temperatures remain unknown. Conventional sleepy-stack logic [1] uses series devices with parallel sleep transistors in both pull-up and pull-down networks. Our `14T-RDSS` circuit (`14t_rdss.sub`) uses two series PMOS headers (`MP_SLEEP1/2`) without bypasses. Two NMOS sleep transistors bypass only the bottom pull-down devices. We compare the total rail and bitline current for each stored state under the same bias.

### C. Hardware Caching vs. Fine-Grained Software Tiering
The 3D-stacked SRAM in [13], [22] adds cache capacity. By contrast, Meswani et al. [6] study stacked memory exposed in the physical address space. Moving an entire 2 MiB page can waste bandwidth if few constituent pages are hot. Memtis [8] adapts classification and page size for tiering, while Mosaic [7] addresses the distinct GPU translation and transfer trade-off.

### D. Modular Evolution: JEDEC LPCAMM2 vs. SO-DIMM
JEDEC’s CAMM2 standard (`JESD318`) covers compression-mounted modules [10]. We model a replaceable dual-channel LPDDR5X module with a 128-bit interface [23]. Micron [9] reports `64%` less module volume and up to `80%` lower system standby power relative to DDR5 SO-DIMMs. Its Crucial release reports up to `58%` lower active power per bus at matched speed. A separate AI-Benchmark comparison at 4800 MT/s reports `61%` lower power. Singh’s preprint [11] models LLM decoding against DDR5-5600 SO-DIMMs.

---

## III. THE SSHTA ARCHITECTURE

### A. System Topology and Tier Organization
SSHTA organizes the integrated APU memory subsystem into three asymmetric tiers (Fig. 1):
- **Tier 1 (Hardware-Managed Cache Proposal):** `128 MiB` 3D-stacked `14T-RDSS` SRAM die (`Cu–Cu` hybrid-bonding target).
- **Tier 2 (OS-Managed Speed Bridge Proposal):** `16 GiB` on-substrate soldered `128-bit` `LPDDR5X-9600` (`153.60 GB/s` interface peak).
- **Tier 3 (OS-Managed Modular Reservoir Proposal):** `32–64 GiB` socketed `128-bit` `LPCAMM2 LPDDR5X-7500` (`120.00 GB/s` interface peak).

![Fig. 1. The proposed SSHTA memory hierarchy. The cache serves Tier 1. The operating system moves 4 KiB pages between soldered and modular memory.](figures/verified/sshta_architecture.png)

In this organization, Tier 1 serves as a hardware-managed last-level cache target, whereas Tiers 2 and 3 occupy disjoint physical address ranges coordinated by the operating system's MOST driver.

### B. Tier 1: 14T-RDSS SRAM Bitcell Circuit Design
The proposed Tier 1 cache is built around a 14-transistor Read-Decoupled Sleepy-Stack (`14T-RDSS`) bitcell combining a two-transistor isolated read port [3], [4] with series PMOS headers and partial pull-down sleepy-stack branches adapted from [1]. Fig. 2 shows a terminal schematic drawn from the canonical netlist. The native LTspice sheet is `14t_rdss_active.asc`.

![Fig. 2. The 14T-RDSS cell. Matching labels connect terminals. D, G, S and B denote drain, gate, source and bulk. The LTspice testbench adds a 10 fF read load.](figures/verified/14t_rdss_column.png)

In the cross-coupled core (`14t_rdss.sub`), pull-up PMOS devices (`MP1`, `MP2`; `W = 360 nm, L = 45 nm`) connect to `VDD` through **two series PMOS sleep headers** (`MP_SLEEP1`, `MP_SLEEP2`; `W = 90 nm, L = 45 nm`, gated by `SLEEP_B`) at intermediate nodes `VP_LEFT` and `VP_RIGHT` (with no PMOS bypass devices). Each pull-down NMOS branch splits into two series-stacked devices (`MN1_TOP`/`MN1_BOT` and `MN2_TOP`/`MN2_BOT`; `W = 90 nm, L = 45 nm`), while **two NMOS sleep bypass transistors** (`MN_SLEEP1`, `MN_SLEEP2`; `W = 90 nm, L = 45 nm`, gated by `SLEEP`) connect **across the bottom NMOS devices (`MN1_BOT`, `MN2_BOT`) only** between `LEFT`/`RIGHT` and `VSS`. During active operation, controls are fixed at **`SLEEP = VDD`** and **`SLEEP_B = 0`**. Differential write access uses NMOS pass gates (`MN3`, `MN4`; `W = 180 nm, L = 45 nm`) gated by `WL`, while single-ended reads route through an isolated two-transistor read buffer (`MN5` gated by `RWL`, `MN6` gated by storage node `Q`, `W = 180 nm, L = 45 nm`) discharging a precharged `10 fF` read bitline (`RBL`). All four PMOS bulk terminals tie explicitly to `VDD`, and all ten NMOS bulk terminals tie explicitly to `VSS` (`GND`), preventing floating-node bias ambiguity.

We use Eq. (1) as a simplified weak-inversion approximation for off-state current. The numerical results use the transistor model [17], [18]. Marques et al. [24] also use PTM for transistor characterization in a separate SRAM study.

$$I_{sub} = I_0 \cdot \exp\left(\frac{V_{gs} - V_{th}}{m \cdot v_t}\right) \left(1 - \exp\left(\frac{-V_{ds}}{v_t}\right)\right) \tag{1}$$

Here $I_0$ is a current prefactor, $v_t = kT/q$ is thermal voltage, $m$ is the subthreshold swing factor, and $V_{th}$ is threshold voltage. The `14T-RDSS` cell adds eight transistors to a `6T` design. Its area depends on the physical layout, which we have yet to develop. Banking, sense amplifiers, ECC and 3D stack thermal limits also require study.

### C. Tier 2 and Tier 3 DRAM Subsystems
Tier 2 proposes a `16 GiB` soldered `128-bit` `LPDDR5X-9600` speed bridge operating at `1.05 V`. From interface arithmetic ($\text{MT/s} \times \text{width} / 8{,}000$), a 128-bit bus at `9600 MT/s` yields a theoretical peak burst bandwidth of **153.60 GB/s** (`120.00 GB/s` analytical sustained target under an assumed `78.125%` bus efficiency). Tier 3 proposes a `128-bit` `LPCAMM2` compression socket [10], [23] populated with `LPDDR5X-7500` (`32 GiB` upgradable to `64 GiB`), yielding a theoretical peak of **120.00 GB/s** (`85.00 GB/s` analytical target under an assumed `70.833%` bus efficiency).

### D. OS-Level Memory Management: The MOST Policy
Our **Mirror-Optimized Storage Tiering (MOST)** policy moves 4 KiB pages between Tiers 2 and 3 (Fig. 3). Each Tier 3 access increments a page access counter (`PAC_table`). At $\theta = 3$, Algorithm 1 promotes the page to Tier 2. If Tier 2 has reached capacity $C_{T2}$, the policy first evicts the least recently used page. The policy includes periodic counter decay with $\alpha = 0.85$. The `legacy_code` replay omits decay (Section IV).

Across Tiers 2 and 3, **zero-copy-cost serviced memory latency** ($L_{serviced}$) is defined by Eq. (2):

$$L_{serviced} = h_2 \cdot L_2 + (1 - h_2) \cdot L_3 \tag{2}$$

Using modeled loaded latencies $L_2 = 40.0\text{ ns}$ and $L_3 = 80.0\text{ ns}$ alongside the unpenalized trace hit fraction $h_2 = 0.7701$ gives Eq. (3):

$$L_{serviced} = 0.7701(40.0\text{ ns}) + 0.2299(80.0\text{ ns}) = 49.20\text{ ns} \tag{3}$$

When each 4 KiB promotion or demotion incurs an assumed DMA cost ($t_{mig} = 5.0\ \mu\text{s}$), effective latency ($L_{eff}$) is governed by Eq. (4):

$$L_{eff} = L_{serviced} + \frac{N_{mig} \cdot t_{mig}}{N_{access}} \tag{4}$$

Limiting the average cost of a $5.0\ \mu\text{s}$ copy to $\le 0.50\text{ ns}$ per access requires $K_{access} = N_{access}/N_{mig} \ge 10{,}000$ accesses per migration on average. The trace would need at least 5.73 million accesses for 573 promotions. Our 10,000-request trace falls well short, so Section V-D examines the effect of charging `5.0 µs` per migration.

```
Algorithm 1: MOST Policy (Conceptual)
Input: Stream R, θ = 3, Capacity C_T2, Decay α = 0.85
Output: Dynamic 4 KiB placement (Tier 2 / Tier 3)
 1: PAC_table ← ∅, Tier_2 ← ∅, Hist ← []
 2: for each access req ∈ R do
 3:     pid ← get_page_address(req)
 4:     if pid ∈ Tier_2 then
 5:         Serve Tier 2 (L₂ = 40.0 ns)
 6:         Update_LRU(Hist, pid)
 7:     else
 8:         Serve Tier 3 (L₃ = 80.0 ns)
 9:         PAC_table[pid] ← PAC_table.get(pid,0)+1
10:         if PAC_table[pid] ≥ θ then
11:             if |Tier_2| ≥ C_T2 then
12:                 victim ← Evict_LRU(Hist)
13:                 Demote victim → Tier 3
14:                 Tier_2.remove(victim)
15:             end if
16:             Promote pid → Tier 2; Tier_2.add(pid)
17:             Update page tables and TLB
18:         end if
19:     end if
20:     if periodic_quantum_expired() then
21:         for p ∈ PAC_table.keys() do
22:             PAC_table[p] ← ⌊PAC_table[p] · α⌋
23:         end for
24:     end if
25: end for
```

![Fig. 3. MOST serves each miss in Tier 3 before checking the promotion threshold. Eviction applies only in the bounded run. The decay run updates counters every 1,000 requests.](figures/verified/sshta_most_flowchart.png)

---

## IV. SIMULATION METHODOLOGY
We evaluate four aspects of SSHTA separately (Fig. 4). The bitcell simulations, interface calculations, proxy timing runs and policy traces answer different questions.

1. **Phase 1 (Nominal Bitcell SPICE Simulations).** We used nominal TT `45 nm` HP-PTM (`45nm_HP.pm`, `https://mec.umn.edu/ptm` [17], [18]). The file `ptm_sha256.txt` records SHA-256 `c9ed2e513523c57a76912a35b2860cb85e4aaa3402b69757d84efa9cc2fb8410` and `CMU-SAFARI/CROW` commit `7f0e6721b0980f176813f9d131143a844ae48cdc`, path `SPICESim/PTM_transistors/HP/45nm_HP.pm`. LTspice 26.0.2 runs used ideal voltage/PWL biases, a lumped `10 fF` RBL load, and explicit `VDD`/`VSS` bulk ties. We excluded process corners, Monte Carlo mismatch and extracted layout parasitics. We compared active reads and writes in the deck and in `14t_rdss_active.asc` (`active_read.csv` in `rdss_active_w71v7s2_` and `rdss_active_4skmirb7`, respectively) across five sampled temperatures (`25, 50, 75, 90, 110°C`, `1.0 V`, `SLEEP=VDD`, `SLEEP_B=0`). We compared total supply and bitline currents in active standby (`rdss_standby_bykdu0za/standby_leakage.csv`) across `6T`, `8T`, and `14T` (`Q=0,1`) at `25°C` and `110°C`. We tested readback after a `1 µs` droop and restore (`rdss_standby_bykdu0za/retention.csv`) across `0.30–1.00 V`, both stored states, and both sleep modes (`sleep_enabled = 0,1`) at `25°C` and `110°C`. We also ran split-loop hold and read SNM sweeps (`rdss_snm_dvydv1_2/snm.csv`, `25°C`, `1 mV` sample grid, butterfly construction [2], [19]) at `0.40, 0.58, 0.70`, and `1.00 V`.
2. **Phase 2 (DRAM Interface Arithmetic & Proxy Runs).** Peak GB/s equals MT/s × bus width / 8,000. We assume efficiencies of `78.125%` and `70.833%`. DRAMSim3 [16], building on DRAMSim2 [15], models 8 GiB (one rank) and 32 GiB (four ranks) of LPDDR4. Both use identical timings and per-rank current parameters (128 bits, BL16, `tCK = 0.83 ns`). The original trace lacked timestamps. We assigned successive cycles to its 100,000 requests (70,158 reads, 29,842 writes) and ran 100,000 cycles without draining the queues. Read latency excludes backpressure before controller admission. A separate Ramulator study [26] split each 64 B line into two 32 B requests across eight x16 channels. We used LPDDR5 commands with LPDDR5X read/write counts [25] of 25/24 at 9600 MT/s and 20/19 from the 7466 bin at a hypothetical 7500 MT/s. Secondary timings derive from the 6400 preset.
3. **Phase 3 (Crossbar Address Routing Smoke Test).** We tested address routing in `gem5` v25.1 [14] in Syscall Emulation mode. A cacheless x86 `TimingSimpleCPU` at 3.0 GHz used `SystemXBar` to access two DDR4-2400 proxy controllers mapped to `AddrRange('512MB')` and `AddrRange(start='512MB', size='2GB')`. We ran a 5,701-instruction hello-world binary. A second x86 test mapped uncached words at 64 B below the 512 MiB boundary and at the boundary, then wrote and checked complementary values for 64 iterations.
4. **Phase 4 (MOST Trace & Cost-Sensitivity Model).** We simulated 10,000 synthetic accesses in Python (`80/20` hot/cold mixture over 1,000 4 KiB pages, $L_2 = 40.0\text{ ns}$, $L_3 = 80.0\text{ ns}$, no periodic decay in the Table IV runs). The seed 43 replay omitted copy charges and capacity limits. We then ran `seed 42` with a `5.0 µs` promotion cost and repeated it with a `100`-page Tier 2 cap, charging equally for promotions and demotions.

![Fig. 4. The four tests use independent inputs. The DRAM simulations use LPDDR4 proxies, while gem5 tests routing with DDR4 controllers. The trace model uses fixed service times.](figures/verified/sshta_toolchain.png)

---

## V. EXPERIMENTAL RESULTS AND ANALYSIS

### A. Phase 1: Nominal 45 nm Bitcell SPICE Characterization (Tier 1)
Table I compares nominal LTspice runs. Both reference cells use 45 nm gates, 360 nm PMOS and 180 nm NMOS widths. At the five sampled temperatures (`25, 50, 75, 90, 110°C`, `10 fF`, `1.0 V`, `SLEEP=VDD`, `SLEEP_B=0`), `14T-RDSS` passed both write (`0`/`1`) and read (`0`/`1`) polarity checks (Fig. 5). Only a stored one discharged the read bitline. The delay excludes decoding and sensing. It rose from **59.02 ps** (`25°C`; also verified in `validation/ltspice_mcp/14t_rdss_active.log` at `5.9018e-11 s`) to **64.09 ps** (`50°C`), **69.82 ps** (`75°C`), **73.57 ps** (`90°C`), and **78.90 ps** (`110°C`).

![Fig. 5. LTspice transient response at 25 °C, 1.0 V and a 10 fF read load. The cell writes and reads zero, then writes and reads one. The read bitline discharges on the second read, with a delay of 59.02 ps.](figures/verified/active_waveform_25c.png)

For each butterfly lobe we found the largest inscribed axis-aligned square and used the smaller side length as SNM [2], [19]. In nominal split-loop active sweeps at `25°C` (`1 mV` grid, Fig. 6), `14T-RDSS` had equal hold and read SNM of **342.0 mV** (`1.00 V`), **259.0 mV** (`0.70 V`), **213.0 mV** (`0.58 V`), and **138.0 mV** (`0.40 V`). In `6T`, SNM fell from `345.0 mV` in hold to `142.0 mV` during reads at `1.00 V`. Read SNM fell to `49.0 mV` at `0.40 V`.

![Fig. 6. Read static noise margin and voltage transfer curves at 25 °C. The smaller butterfly lobe sets the margin at each supply voltage. The transfer curves use 1.0 V.](figures/verified/read_snm.png)

Under matched `1.0 V` active-standby bias (`standby_leakage.csv`, Fig. 7), aggregate terminal (`VDD` supply plus bitline) current for `14T-RDSS` measures **7.93 nA** (`Q=0`) and **11.28 nA** (`Q=1`) at `25°C`, and **35.38 nA** (`Q=0`) and **51.18 nA** (`Q=1`) at `110°C`. At `Q=0`, the cell drew less current than `6T` (`9.30 nA` at `25°C`, `42.93 nA` at `110°C`). At `Q=1`, it drew more than `6T`. The totals in `standby_leakage.csv` cannot identify which transistor paths account for the difference. **`14T-RDSS` did not reduce standby current relative to `6T` in both states.** In the `1 µs` droop/restore sequence (`retention.csv`), all tested hold voltages from `1.00 V` down to **0.30 V** passed readback with restored latch differentials of at least 0.9997 V at `25°C` and `110°C` across both sleep modes (`0` and `1`). However, at `110°C` with `sleep_enabled = 1` (`SLEEP = 0, SLEEP_B = VDD`), internal differential storage (`hold_zero`/`hold_one` at `t = 1,024 ns`) decays within `1 µs` to **`0.1091 V` / `0.1365 V`** at `0.30 V` (`0.4887 / 0.5219 V` at `1.00 V`), compared with `0.2972 / 0.2972 V` (`0.30 V`) under `sleep_enabled = 0`. Thus **`0.30 V` was the lowest tested voltage that passed the `1 µs` readback test in noiseless TT SPICE**. At 0.30 V the two differentials were still falling at 1,024 ns. Steady-state retention, array Vmin and yield remain unknown.

![Fig. 7. Total supply and bitline current in active standby at 1.0 V. The comparison covers both stored states at 25 °C and 110 °C.](figures/verified/active_standby.png)

#### TABLE I (Part 1): Nominal 45 nm HP-PTM Active Read Delay & 1 µs Droop/Restore (LTspice 26.0.2, Ideal Biases)
| Bitcell Metric | 6T / 8T | 14T-RDSS (Proposed) |
|---|---|---|
| Cell read-1 delay @ 25 / 50 / 75°C (`10 fF`, `1.0 V`) | — | **59.02 / 64.09 / 69.82 ps** (`rdss_active_w71v7s2_`) |
| Cell read-1 delay @ 90 / 110°C (`10 fF`, `1.0 V`) | — | **73.57 / 78.90 ps** (0/1 writes & reads pass) |
| 1 µs Droop/Restore (`25°C` & `110°C`, sleep `0` & `1`) | — | **0.30 V pass** (`110°C sleep=1` decays to `0.1091/0.1365 V` pre-restore; not Vmin/yield) |

#### TABLE I (Part 2): Nominal 45 nm HP-PTM Split-Loop SNM & Active Standby Current (25°C / 110°C)
| Bitcell Metric | 6T | 8T | 14T-RDSS (Proposed) |
|---|---|---|---|
| Active hold SNM @ 1.00 / 0.70 V (`25°C`) | 345.0 / 258.0 mV | 345.0 / 258.0 mV | **342.0 / 259.0 mV** (`snm.csv`) |
| Active hold SNM @ 0.58 / 0.40 V (`25°C`) | 210.0 / 135.0 mV | 210.0 / 135.0 mV | **213.0 / 138.0 mV** (`snm.csv`) |
| Read SNM @ 1.00 / 0.70 V (`25°C`) | 142.0 / 105.0 mV | 345.0 / 258.0 mV | **342.0 / 259.0 mV** (`snm.csv`) |
| Read SNM @ 0.58 / 0.40 V (`25°C`) | 84.0 / 49.0 mV | 210.0 / 135.0 mV | **213.0 / 138.0 mV** (`snm.csv`) |
| Active Standby @ 25°C (`Q=0/1`, `1.0 V`) | 9.30 / 9.30 nA | 9.45 / 12.81 nA | **7.93 / 11.28 nA** (no across-state win) |
| Active Standby @ 110°C (`Q=0/1`, `1.0 V`) | 42.93 / 42.93 nA | 43.97 / 59.78 nA | **35.38 / 51.18 nA** (no across-state win) |

### B. Phase 2: DRAM Bandwidth Bounds and LPDDR4-Proxy Metrics
Table II reports mean power and read latency under saturation. The one- and four-rank proxies acknowledged 6,056/2,656 and 8,183/3,552 reads/writes, respectively. The power and latency differences reflect unequal trace prefixes and rank counts. The runs cannot isolate either effect or predict LPDDR5X performance.

Unpaced logical rates through the last callback were 30.020 GB/s (16 GiB, one rank, 9600) and 33.533 GB/s (32 GiB, two ranks, 7500). At 16 GB/s offered load, reads averaged 98.675 and 110.253 ns including source waiting. Scaling five timing counts by 1.2 and rounding up cut rates to 28.515 and 32.681 GB/s. Write callbacks can precede media completion. We interpolated mean read latency between 4, 10 and 16 GB/s. Six Ramulator tests at 8, 12.8 and 16 GB/s using one shuffled order gave 0.424% mean absolute percentage error (maximum 1.345%). These comparisons use simulated callbacks. LPDDR5X hardware calibration remains open. The policy retains its 40/80 ns assumptions.

#### TABLE II: Tiered DRAM Interface Bounds, Analytical Targets & LPDDR4-Proxy Metrics
| Architectural Metric (Evidence Scope) | Tier 2: Soldered LPDDR5X-9600 | Tier 3: Modular LPCAMM2-7500 |
|---|---|---|
| Physical Form Factor (Design Proposal) | Substrate-Soldered Array | Socketed LPCAMM2 (`JESD318`) |
| Proposed Capacity (Design Proposal) | 16 GiB | 32 GiB (upgradable to 64 GiB) |
| Peak Burst Bandwidth (Interface Arithmetic) | **153.60 GB/s** (`128b × 9600 MT/s`) | **120.00 GB/s** (`128b × 7500 MT/s`) |
| Sustained Bandwidth Target (Analytical Assumption) | 120.00 GB/s (`78.125%` eff.) | 85.00 GB/s (`70.833%` eff.) |
| Average Read Latency (DRAMSim3 LPDDR4 Proxy) | 1,030.13 cycles | 1,191.28 cycles |
| Mean Power (DRAMSim3 LPDDR4 Proxy) | 2.86 W | 5.15 W |

### C. Phase 3: Crossbar Routing Smoke Test (gem5)
The 5,701-instruction SE-mode hello-world binary in `gem5` v25.1 completed at tick `382,007,277`. It sent `65,455 B` of reads and `7,160 B` of writes to `AddrRange('512MB')`, with `0 B` routed to `AddrRange('512MB', size='2GB')` (Table III). The separate 710-instruction boundary test completed with zero mismatches and recorded 256 B of CPU data reads and 256 B of writes per controller.

#### TABLE III: gem5 Hello-World Routing Test (x86 SE, DDR4-2400 Proxy Controllers)
| Architectural Metric | Extracted gem5 Value | Validation Scope |
|---|---|---|
| CPU Simulation Model | x86 `TimingSimpleCPU` (3.0 GHz) | SE-mode hello-world (`5,701` insts) |
| Range 1 (`AddrRange('512MB')`) | `65,455 B` Read / `7,160 B` Write | Targeted by smoke binary |
| Range 2 (`AddrRange('512MB', size='2GB')`) | `0 Bytes` | Unaccessed; contention untested |

### D. Phase 4: OS-Level MOST Policy and Copy-Cost Sensitivity
Seed 43 reproduced the original unpenalized totals in Table IV. The original seed is unknown. Both sensitivity tests used seed 42. Without copy costs or evictions, mean service latency fell by `38.51%` (`49.20 ns` vs. `80.00 ns`). Charging `5.0 µs` for each of the 543 promotions in `seed 42` increased latency (`+271.50 ns/request`). Mean latency reached **320.41 ns**, `4.0×` the `80.00 ns` baseline. With a 100-page Tier 2 limit, repeated LRU evictions drove latency to `4,784.82 ns` across `4,769` promotions and `4,669` demotions.

#### TABLE IV (Part 1): MOST Trace Results & Penalized Unbounded Sensitivity
| MOST Policy Metric | Unpenalized (Seed 43) | Penalized Sensitivity (Seed 42, `5 µs/mig`) |
|---|---|---|
| Trace Configuration | 10,000 reqs (80/20 hot/cold) | 10,000 reqs (80/20 hot/cold) |
| Tier 2 Serviced Hits | 7,701 (`77.01%`) | 7,772 (`77.72%`) |
| Dynamic Promotions / Demotions | 573 / 0 | 543 / 0 |
| Zero-Copy Serviced Latency | `49.20 ns` (`-38.51%`) | `48.91 ns` (`-38.86%`) |
| Effective Latency (`5.0 µs` Charged) | Not modeled | **320.41 ns** (`+300.5%`) |

#### TABLE IV (Part 2): Bounded Tier 2 Capacity Sensitivity (Seed 42, 100-Page Cap)
| MOST Policy Metric | Bounded Sensitivity (Seed 42, 100-page cap) |
|---|---|
| Trace Configuration | 10,000 reqs (80/20 hot/cold) |
| Tier 2 Serviced Hits | 3,546 (`35.46%`) |
| Dynamic Promotions / Demotions | 4,769 / 4,669 |
| Zero-Copy Serviced Latency | `65.82 ns` |
| Effective Latency (`5.0 µs` Charged) | **4,784.82 ns** (`+5,881.0%`) |

---

## VI. DISCUSSION AND LIMITATIONS
Table V compares SSHTA's proposed interface targets against commercial client/workstation APU memory architectures. The listed fixed-memory systems offer higher peaks (`136.5–819 GB/s`) at the expense of non-upgradeable memory, whereas dual DDR5-5600 SO-DIMMs allow upgrades but cap theoretical interface peak at `89.6 GB/s`. The `153.60 GB/s` bridge and `120.00 GB/s` modular `LPCAMM2` tier are separate interface targets. Micron’s `64%` volume reduction, active-power figures (up to `58%` at matched speed and `61%` for AI-Benchmark at 4800 MT/s) and up to `80%` standby savings [9] describe vendor comparisons only.

#### TABLE V (Part 1): Commercial Interface-Peak Comparison — Memory Technology & Peak Bandwidth
| Architecture | Memory Technology | Interface Peak Bandwidth |
|---|---|---|
| Illustrative dual-channel laptop | Dual-Channel DDR5-5600 SO-DIMM | 89.6 GB/s |
| [Intel Core Ultra 9 288V](https://www.intel.com/content/www/us/en/products/sku/240961/intel-core-ultra-9-processor-288v-12m-cache-up-to-5-10-ghz/specifications.html) | On-Package LPDDR5X-8533 | 136.5 GB/s |
| [AMD Ryzen AI Max+ 395](https://www.amd.com/en/products/processors/laptop/ryzen/ai-300-series/amd-ryzen-ai-max-plus-395.html) | Onboard LPDDR5X-8000 | 256.0 GB/s |
| [Apple M2 Ultra](https://www.apple.com/newsroom/2023/06/apple-introduces-m2-ultra/) | Unified memory | 800 GB/s |
| [Apple M3 Ultra](https://support.apple.com/en-us/122211) | Unified memory | 819 GB/s |
| **SSHTA (Proposed Targets)** | **3-Tier (14T SRAM + LPDDR5X + LPCAMM2)** | **153.60 GB/s (T2) / 120.00 GB/s (T3)** |

#### TABLE V (Part 2): Commercial Interface-Peak Comparison — Capacity & Upgradeability
| Architecture | Capacity | User Upgradeable? |
|---|---|---|
| Illustrative dual-channel laptop | Platform-dependent | Yes |
| [Intel Core Ultra 9 288V](https://www.intel.com/content/www/us/en/products/sku/240961/intel-core-ultra-9-processor-288v-12m-cache-up-to-5-10-ghz/specifications.html) | Up to 32 GB | No |
| [AMD Ryzen AI Max+ 395](https://press.asus.com/news/press-releases/asus-proart-px13/) | Up to 128 GB | No |
| [Apple M2 Ultra](https://www.apple.com/newsroom/2023/06/apple-introduces-m2-ultra/) | Up to 192 GB | No |
| [Apple M3 Ultra](https://www.apple.com/newsroom/2025/03/apple-reveals-m3-ultra-taking-apple-silicon-to-a-new-extreme/) | Up to 512 GB at launch | No |
| **SSHTA (Proposed Targets)** | **128 MiB + 16 GiB + 32–64 GiB** | **Yes (Tier 3 LPCAMM2)** |

**Limitations.** Four constraints affect how we interpret these results.
1. **Bitcell limits:** With Q=1, active standby current exceeded 6T at 25°C (11.28 vs. 9.30 nA) and 110°C (51.18 vs. 42.93 nA). Readback after droop leaves sleep leakage, layout area, sensing, banking, ECC, process yield and stack thermals unresolved. In SSHTA-X, a trimmed 4 KiB OpenRAM model with a resized write driver gave the expected sampled levels at three corners at 3 ns. Controller timing missed 1 GHz. The proposed 128 MiB 14T array remains unverified.
2. **DRAM Sensitivity:** Across 14 full-trace runs, increasing the arrival gap from 1 to 64 cycles cut controller read latency from 1,030.86 to 73.76 cycles for Tier 2 and 1,201.77 to 65.55 for Tier 3. At gap 1, including pre-admission delay reversed the ordering (529,963.07 vs. 375,630.53 cycles). The 256 B transaction counter on 64 B address spacing cannot establish LPDDR5X bandwidth.
3. **System Routing Coverage:** The `gem5` [14] check used one x86 core across two DDR4 proxy ranges. Multi-agent contention remains untested.
4. **Migration cost:** With the same copy charge in both directions, a 100-page cap drove latency to 4,784.82 ns. SSHTA-X investigates cost-aware promotion.

---

## VII. CONCLUSION
SSHTA pairs SRAM with soldered and modular LPDDR5X. The 14T cell preserved nominal read SNM. At 5 µs per copy, mean latency rose from 48.91 to 320.41 ns. A promotion pays off only if access savings cover the copy cost before eviction.

---

## ACKNOWLEDGMENT

OpenAI Codex and Google Gemini 4 Hydrogen assisted with drafting and revising the abstract and main text, preparing figures and tables, writing analysis scripts, and checking simulation results and citations.

## REFERENCES
[1] J.-C. Park and V. J. Mooney III, "Pareto points in SRAM design using the sleepy stack approach," in *VLSI-SoC: From Systems to Silicon* (IFIP WG 10.5 Int. Conf. VLSI-SoC), Springer, pp. 163–177, 2007, doi: 10.1007/978-0-387-73661-7_11. [IFIP copy](https://opendl.ifip-tc6.org/db/conf/vlsi/vlsisoc2005/ParkM05.pdf).  
[2] E. Seevinck, F. J. List, and J. Lohstroh, "Static-noise margin analysis of MOS SRAM cells," *IEEE J. Solid-State Circuits*, vol. 22, no. 5, pp. 748–754, Oct. 1987, doi: 10.1109/JSSC.1987.1052809.  
[3] J. P. Kulkarni, J. Keane, K.-H. Koo, S. Nalam, Z. Guo, E. Karl, and K. Zhang, "5.6 Mb/mm² 1R1W 8T SRAM arrays operating down to 560 mV utilizing small-signal sensing with charge shared bitline and asymmetric sense amplifier in 14 nm FinFET CMOS technology," *IEEE J. Solid-State Circuits*, vol. 52, no. 1, pp. 229–239, Jan. 2017, doi: 10.1109/JSSC.2016.2607219. [Author copy](https://sites.utexas.edu/CRL/files/2018/11/27_ASA_JSSC_2017.pdf).  
[4] H. Mori, T. Nakagawa, Y. Kitahara, Y. Kawamoto, K. Takagi, S. Yoshimoto, S. Izumi, H. Kawaguchi, and M. Yoshimoto, "A 28-nm FD-SOI 8T dual-port SRAM for low-energy image processor with selective sourceline drive scheme," *IEEE Trans. Circuits Syst. I, Reg. Papers*, vol. 66, no. 4, pp. 1442–1453, Apr. 2019, doi: 10.1109/TCSI.2018.2885536. [Accepted manuscript](https://da.lib.kobe-u.ac.jp/da/kernel/90008144/90008144.pdf).  
[5] P. Zhao, H.-D. Zhao, L. Li, Z. Li, M. Jia, X. Li, and S.-S. Qiao, "A 0.31-V 16-Kb 9T SRAM with enhanced sensing margin and read performance for low-power applications," *IEEE Trans. Very Large Scale Integr. (VLSI) Syst.*, vol. 34, no. 2, pp. 672–676, Feb. 2026, doi: 10.1109/TVLSI.2025.3624842.  
[6] M. R. Meswani, S. Blagodurov, D. Roberts, J. Slice, M. Ignatowski, and G. H. Loh, "Heterogeneous memory architectures: A HW/SW approach for mixing die-stacked and off-package memories," in *Proc. 21st IEEE Int. Symp. High Perform. Comput. Archit. (HPCA)*, pp. 126–136, 2015, doi: 10.1109/HPCA.2015.7056027.  
[7] R. Ausavarungnirun, J. Landgraf, V. Miller, S. Ghose, J. Gandhi, C. J. Rossbach, and O. Mutlu, "Mosaic: A GPU memory manager with application-transparent support for multiple page sizes," in *Proc. 50th Annu. IEEE/ACM Int. Symp. Microarchitecture (MICRO-50)*, Oct. 2017, doi: 10.1145/3123939.3123975.  
[8] T. Lee, S. K. Monga, C. Min, and Y. I. Eom, "Memtis: Efficient memory tiering with dynamic page classification and page size determination," in *Proc. 29th ACM SIGOPS Symp. Operating Systems Principles (SOSP)*, Oct. 2023, doi: 10.1145/3600006.3613167.  
[9] Micron Technology, “[LPCAMM2](https://www.micron.com/products/memory/dram-components/lpddr/lpcamm2),” product specifications, nn. 1–2. See also “[Micron delivers Crucial LPCAMM2](https://investors.micron.com/news/press-release/2024/Micron-Delivers-Crucial-LPCAMM2-with-LPDDR5X-Memory-for-the-New-AI-Ready-Lenovo-ThinkPad-P1-Gen-7-Workstation-05-07-2024/default.aspx),” May 7, 2024, n. 1, and *Micron LPDDR5X CAMM2 Technical Brief*, p. 5, n. 4.
[10] JEDEC Solid State Technology Association, "Compression Attached Memory Module (CAMM2) Common Standard," JESD318, Nov. 2023, revised as JESD318A, ver. 1.10, Dec. 2024.
[11] B. Singh, "Benchmarking the impact of LPCAMM2 vs. DDR5 SO-DIMM architectures on large language model (LLM) inference," *TechRxiv* (preprint), Dec. 2025, doi: 10.36227/techrxiv.176591390.00588709/v1.  
[12] A. Rico et al., "AMD XDNA NPU in Ryzen AI processors," *IEEE Micro*, vol. 44, no. 6, pp. 73–82, Nov.-Dec. 2024, doi: 10.1109/MM.2024.3423692.  
[13] J. Wuu et al., "3D V-Cache: The implementation of a hybrid-bonded 64MB stacked cache for a 7nm x86-64 CPU," in *Proc. IEEE Int. Solid-State Circuits Conf. (ISSCC)*, pp. 428–429, Feb. 2022, doi: 10.1109/ISSCC42614.2022.9731565.  
[14] N. Binkert et al., "The gem5 simulator," *ACM SIGARCH Comput. Archit. News*, vol. 39, no. 2, pp. 1–7, Aug. 2011, doi: 10.1145/2024716.2024718.  
[15] P. Rosenfeld, E. Cooper-Balis, and B. Jacob, "DRAMSim2: A cycle accurate memory system simulator," *IEEE Comput. Archit. Lett.*, vol. 10, no. 1, pp. 16–19, Jan.-Jun. 2011, doi: 10.1109/L-CA.2011.4. [Author copy](https://user.eng.umd.edu/~blj/papers/cal-2011.pdf).  
[16] S. Li, Z. Yang, D. Reddy, A. Srivastava, and B. Jacob, "DRAMsim3: A cycle-accurate, thermal-capable DRAM simulator," *IEEE Comput. Archit. Lett.*, vol. 19, no. 2, pp. 110–113, Jul.-Dec. 2020, doi: 10.1109/LCA.2020.2973991. [Online]. Available: https://github.com/umd-memsys/DRAMsim3  
[17] W. Zhao and Y. Cao, "New generation of Predictive Technology Model for sub-45 nm early design exploration," *IEEE Trans. Electron Devices*, vol. 53, no. 11, pp. 2816–2823, Nov. 2006, doi: 10.1109/TED.2006.884077.  
[18] Predictive Technology Model (PTM), University of Minnesota (`https://mec.umn.edu/ptm`), 45 nm High-Performance CMOS ([45nm_HP.pm](https://raw.githubusercontent.com/CMU-SAFARI/CROW/7f0e6721b0980f176813f9d131143a844ae48cdc/SPICESim/PTM_transistors/HP/45nm_HP.pm), CMU-SAFARI/CROW).
[19] N. Damrongplasit, “[Study of Variability in Advanced Transistor Technologies](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2015/Archive/EECS-2015-37.pdf),” Univ. of California, Berkeley, Tech. Rep. UCB/EECS-2015-37, May 2015, Fig. 1.14.
[20] W. Gul, M. Shams, and D. Al-Khalili, “[SRAM cell design challenges in modern deep sub-micron technologies: An overview](https://www.mdpi.com/2072-666x/13/8/1332),” *Micromachines*, vol. 13, art. 1332, 2022, doi: 10.3390/mi13081332.
[21] AMD, “[AMD Ryzen AI for Business](https://www.amd.com/en/products/processors/business-systems/ryzen-ai.html),” FAQ on AI workloads.
[22] AMD, “[AMD 3D V-Cache Technology](https://www.amd.com/en/products/processors/technologies/3d-v-cache.html),” cache die and hybrid bonding, note 4.
[23] Micron, “[AI keeps evolving. Can your laptop keep up?](https://www.micron.com/about/blog/memory/dram/lpcamm2-memory-that-grows-with-ai),” LPCAMM2 module width and data rate.
[24] C. M. Marques et al., “[Evaluation of a simplified modeling approach for SEE cross-section prediction: A case study of SEU on 6T SRAM cells](https://www.mdpi.com/2079-9292/13/10/1954),” *Electronics*, vol. 13, art. 1954, 2024, doi: 10.3390/electronics13101954.

[25] Intel, “[Core Ultra Processors Series 3 Datasheet](https://cdrdv2.intel.com/v1/dl/getContent/872188#page=155),” vol. 1, doc. 872188, rev. 002, Sec. 17.1.3, May 2026.

[26] SAFARI Research Group, “[Ramulator 2.1](https://github.com/CMU-SAFARI/ramulator2),” LPDDR5 and HBM4 models, commit 7bead6cb.
