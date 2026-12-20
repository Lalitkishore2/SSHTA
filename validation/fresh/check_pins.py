#!/usr/bin/env python3
"""Check selected numerical and connectivity invariants in the paper evidence."""

import csv
import json
from pathlib import Path
from statistics import mean


ROOT = Path(__file__).resolve().parents[2]
VALIDATION = ROOT / "validation"
CIRCUIT = ROOT / "simulations/rdss"
RUNS = VALIDATION / "fresh/circuit/deck"


def rows(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def verify_circuit():
    def devices(path):
        return {tokens[0]: tokens[1:] for tokens in (
            line.upper().split() for line in path.read_text(encoding="utf-8").splitlines()
            if line.startswith(("M", "m"))
        )}

    canonical = devices(CIRCUIT / "netlists/14t_rdss.sub")
    export = devices(VALIDATION / "fresh/circuit/mcp/14t_rdss_exported.net")
    active_nets = {"VSS": "0", "SLEEP": "VDD", "SLEEP_B": "0", "NMOS": "RDSS_NMOS", "PMOS": "RDSS_PMOS"}
    assert len(canonical) == 14
    assert {name: [active_nets.get(value, value) for value in pins] for name, pins in canonical.items()} == export
    assert all(pins[3] == ("VSS" if pins[4] == "NMOS" else "VDD") for pins in canonical.values())

    delay = rows(RUNS / "rdss_active_w71v7s2_/active_read.csv")
    assert [int(r["temperature_c"]) for r in delay] == [25, 50, 75, 90, 110]
    assert [round(float(r["read_delay_ps"]), 2) for r in delay] == [59.02, 64.09, 69.82, 73.57, 78.9]
    assert all(float(r["rbl_read_zero"]) >= 0.9 and float(r["rbl_read_one"]) <= 0.1 for r in delay)

    standby = rows(RUNS / "rdss_standby_bykdu0za/standby_leakage.csv")
    current = {(int(r["temperature_c"]), r["cell"], int(r["q"])): float(r["standby_pa"]) / 1000 for r in standby}
    for temp in (25, 110):
        assert current[temp, "14T", 0] < current[temp, "6T", 0]
        assert current[temp, "14T", 1] > current[temp, "6T", 1]
    retention = rows(RUNS / "rdss_standby_bykdu0za/retention.csv")
    tested_points = {(int(r["temperature_c"]), float(r["hold_v"]), int(r["sleep_enabled"])) for r in retention}
    assert tested_points == {(t, v, s) for t in (25, 110) for v in (0.3, 0.4, 0.58, 0.7, 1.0) for s in (0, 1)}
    assert all(r["zero_readback_pass"] == r["one_readback_pass"] == "True" for r in retention)

    margins = rows(RUNS / "rdss_snm_dvydv1_2/snm.csv")
    at_one_volt = {(r["cell"], r["mode"]): round(float(r["snm_mv"])) for r in margins if float(r["supply_v"]) == 1}
    assert at_one_volt == {("6T", "hold"): 345, ("6T", "read"): 142, ("8T", "hold"): 345,
                           ("8T", "read"): 345, ("14T", "hold"): 342, ("14T", "read"): 342}
    print("Circuit: canonical and exported 14-device pin maps agree; delay, standby, readback and SNM checks pass.")



if __name__ == "__main__":
    verify_circuit()
