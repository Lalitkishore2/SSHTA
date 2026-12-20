#!/usr/bin/env python3
"""Simulate 14T retention and matched active-standby leakage under 45 nm PTM."""

import argparse
import csv
import hashlib
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from run_sram_spice import CIRCUIT_DIR, read_measurements


NETLISTS = CIRCUIT_DIR / "netlists"
RETENTION_VOLTS = (0.30, 0.40, 0.58, 0.70, 1.00)
TEMPERATURES = (25, 110)
CELLS = {
    "6T": "Q QB {bl} {blb} WL VDD 0 SRAM6",
    "8T": "Q QB {bl} {blb} WL VDD 0 VDD 0 SRAM8",
    "14T": "Q QB {bl} {blb} WL VDD 0 VDD 0 VDD 0 RDSS14",
}


def run_deck(executable, directory, name, deck):
    path = directory / (name + ".cir")
    path.write_text(deck, encoding="ascii")
    subprocess.run([executable, "-b", "-run", str(path)], cwd=directory, check=True, timeout=60)
    return read_measurements(path.with_suffix(".log"))


def retention_rows(executable, directory):
    template = (NETLISTS / "14t_rdss_retention.cir").read_text(encoding="ascii")
    for temp in TEMPERATURES:
        for voltage in RETENTION_VOLTS:
            for asleep in (0, 1):
                params = f".param DUT_TEMP={temp} VRET={voltage:g} SLEEP_DURING_HOLD={asleep}"
                deck = template.replace(".param DUT_TEMP=25 VRET=0.3 SLEEP_DURING_HOLD=1", params)
                name = f"retention_{temp}c_{round(voltage*1000)}mv_sleep{asleep}"
                values = run_deck(executable, directory, name, deck)
                if min(values["before_zero"], values["before_one"]) < 0.8:
                    raise RuntimeError(f"{name}: initial write failed")
                yield {
                    "temperature_c": temp, "hold_v": voltage, "hold_us": 1, "sleep_enabled": asleep,
                    "zero_readback_pass": values["restored_zero"] >= 0.8 and values["read_i_zero"] >= 0.9,
                    "one_readback_pass": values["restored_one"] >= 0.8 and values["read_i_one"] <= 0.1,
                    **values,
                }


def leakage_rows(executable, directory):
    template = """* Matched active standby at 1 V, WL and RWL low after write
.include "45nm_HP.pm"
.include "14t_rdss.sub"
.include "6t_8t_reference.sub"
.temp {temp}
VRAIL VDD 0 1
VLOW BL_LOW 0 PWL(0 0 3n 0 3.1n 1)
VWL WL 0 PWL(0 0 1n 0 1.1n 1 2n 1 2.1n 0)
XCELL {pins}
.ic V(Q)={initial_q} V(QB)={initial_qb}
.tran 0 200n 0 50p
.meas tran storage_difference FIND V({high},{low}) AT=190n
.meas tran supply_a AVG (-I(VRAIL)-I(VLOW)) FROM=150n TO=200n
.end
"""
    for temp in TEMPERATURES:
        for cell, ports in CELLS.items():
            for state in (0, 1):
                high, low = ("Q", "QB") if state else ("QB", "Q")
                bl, blb = ("VDD", "BL_LOW") if state else ("BL_LOW", "VDD")
                name = f"standby_{cell}_{temp}c_state{state}"
                deck = template.format(
                    temp=temp, pins=ports.format(bl=bl, blb=blb), initial_q=1-state,
                    initial_qb=state, high=high, low=low,
                )
                values = run_deck(executable, directory, name, deck)
                if values["storage_difference"] < 0.8:
                    raise RuntimeError(f"{name}: active standby lost the written state")
                yield {
                    "temperature_c": temp, "cell": cell, "q": state,
                    "standby_pa": values["supply_a"] * 1e12, **values,
                }


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    local = Path(os.environ.get("LOCALAPPDATA", ".")) / "Programs/ADI/LTspice/LTspice.exe"
    parser.add_argument("--ltspice", default=os.environ.get("LTSPICE_BIN", str(local)))
    local_model = Path(__file__).resolve().parents[2] / "local-inputs/models/45nm_HP.pm"
    default_model = local_model if local_model.is_file() else Path("C:/SSHTA_Sim/models/45nm_HP.pm")
    parser.add_argument("--model", type=Path, default=os.environ.get("PTM_MODEL", str(default_model)))
    parser.add_argument("--output-dir", type=Path, default=CIRCUIT_DIR / "results")
    args = parser.parse_args()
    executable = shutil.which(args.ltspice)
    if not executable or not args.model.is_file():
        parser.error("Set LTSPICE_BIN and PTM_MODEL to available simulator and model files.")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="rdss_standby_", dir=args.output_dir.resolve()))
    model_copy = directory / "45nm_HP.pm"
    shutil.copyfile(args.model, model_copy)
    for name in ("14t_rdss.sub", "6t_8t_reference.sub"):
        shutil.copyfile(NETLISTS / name, directory / name)
    (directory / "ptm_sha256.txt").write_text(hashlib.sha256(model_copy.read_bytes()).hexdigest() + "\n", encoding="ascii")
    try:
        write_csv(directory / "standby_leakage.csv", list(leakage_rows(executable, directory)))
        write_csv(directory / "retention.csv", list(retention_rows(executable, directory)))
    finally:
        model_copy.unlink()
    print(f"LTspice retention and active-standby evidence: {directory}")


if __name__ == "__main__":
    main()
