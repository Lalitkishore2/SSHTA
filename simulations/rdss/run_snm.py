#!/usr/bin/env python3
"""Extract active-mode hold and read SNM from split-loop LTspice transfer curves."""

import argparse
import csv
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from run_sram_spice import CIRCUIT_DIR, read_measurements


def model_devices():
    directory = CIRCUIT_DIR / "netlists"
    references = (directory / "6t_8t_reference.sub").read_text().split(".ends SRAM6")
    devices = lambda deck: [line.split() for line in deck.splitlines() if line.startswith("M")]
    six = devices(references[0])
    return {
        "6T": six,
        "8T": six + devices(references[1]),
        "14T": devices((directory / "14t_rdss.sub").read_text()),
    }


def split_loop_netlist(devices, cell, mode, supply):
    lines = [
        f"* {cell} {mode} split-loop active-mode VTC at {supply:g} V",
        '.include "45nm_HP.pm"', ".temp 25",
        f"VDD_SRC VDD 0 {supply:g}", "VINPUT VIN 0 0",
        f"VWL WL 0 {supply if cell == '6T' and mode == 'read' else 0:g}",
        f"VRWL RWL 0 {supply if cell != '6T' and mode == 'read' else 0:g}",
    ]
    replacements = {"VSS": "0", "BL": "VDD", "BLB": "VDD", "RBL": "VDD",
                    "SLEEP": "VDD", "SLEEP_B": "0"}
    for name, drain, gate, source, bulk, model, *sizes in devices:
        if gate in {"Q", "QB"} and name != "MN6":
            gate = "VIN"
        pins = [replacements.get(pin, pin) for pin in (drain, gate, source, bulk)]
        lines.append(" ".join([name, *pins, model, *sizes]))
    if cell == "6T":
        lines = [line for line in lines if not line.startswith("VRWL")]
    lines.extend((f".dc VINPUT 0 {supply:g} 0.001", ".save V(Q) V(QB)", ".end"))
    return "\n".join(lines) + "\n"


def read_vtc(path):
    data = path.read_bytes()
    marker = "Binary:\n"
    encoding = "utf-16le" if marker.encode("utf-16le") in data else "ascii"
    header, payload = data.split(marker.encode(encoding), 1)
    header_text = header.decode(encoding)
    variables = re.findall(r"^\s*(\d+)\s+(\S+)\s+voltage\s*$", header_text, re.M | re.I)
    count = int(re.search(r"No\. Variables:\s*(\d+)", header_text)[1])
    assert "fastaccess" not in header_text.lower(), "Expected interleaved DC raw data"
    dtype = np.dtype([("axis", "<f8"), *((f"trace{idx}", "<f4") for idx in range(1, count))])
    data = np.frombuffer(payload, dtype=dtype)
    traces = {name.lower(): data[f"trace{idx}"] for idx, name in variables if idx != "0"}
    return data["axis"], traces["v(q)"], traces["v(qb)"]


def lobe_margins(x, q, qb):
    # Monotone VTCs bound an axis-aligned square with endpoints x0, x0+s.
    # A square fits when the upper curve at x0+s stays at least s above
    # the lower curve at x0. Restrict the search to each single lobe.
    mirror_x, indices = np.unique(qb[::-1], return_index=True)
    inside = (x >= mirror_x[0]) & (x <= mirror_x[-1])
    xx = x[inside]
    direct = q[inside]
    mirror = np.interp(xx, mirror_x, x[::-1][indices])
    margins = []
    step = float(x[1] - x[0])
    for upper, lower in ((direct, mirror), (mirror, direct)):
        positive = np.flatnonzero(upper > lower)
        spans = np.split(positive, np.where(np.diff(positive) > 1)[0] + 1)
        best = 0
        for span in spans:
            if len(span) < 2:
                continue
            hi, lo = upper[span], lower[span]
            for offset in range(best + 1, len(span)):
                if np.any(hi[offset:] - lo[:-offset] >= offset * step):
                    best = offset
                else:
                    break
        margins.append(best * step)
    return margins


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    default_exe = Path(os.environ.get("LOCALAPPDATA", ".")) / "Programs/ADI/LTspice/LTspice.exe"
    parser.add_argument("--ltspice", default=os.environ.get("LTSPICE_BIN", str(default_exe)))
    local_model = Path(__file__).resolve().parents[2] / "local-inputs/models/45nm_HP.pm"
    default_model = local_model if local_model.is_file() else Path("C:/SSHTA_Sim/models/45nm_HP.pm")
    parser.add_argument("--model", type=Path, default=os.environ.get("PTM_MODEL", str(default_model)))
    parser.add_argument("--output-dir", type=Path, default=CIRCUIT_DIR / "results")
    args = parser.parse_args()
    executable = shutil.which(args.ltspice)
    if not executable or not args.model.is_file():
        parser.error("Set LTSPICE_BIN and PTM_MODEL to available simulator and model files.")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="rdss_snm_", dir=args.output_dir.resolve()))
    model = directory / "45nm_HP.pm"
    shutil.copyfile(args.model, model)
    (directory / "ptm_sha256.txt").write_text(hashlib.sha256(model.read_bytes()).hexdigest() + "\n", encoding="ascii")
    rows = []
    try:
        for cell, devices in model_devices().items():
            for mode in ("hold", "read"):
                for supply in (0.4, 0.58, 0.7, 1.0):
                    path = directory / f"{cell}_{mode}_{round(supply*1000)}mV.cir"
                    path.write_text(split_loop_netlist(devices, cell, mode, supply), encoding="ascii")
                    subprocess.run([executable, "-b", "-run", str(path)], cwd=directory, check=True, timeout=60)
                    read_measurements(path.with_suffix(".log"))
                    vin, q, qb = read_vtc(path.with_suffix(".raw"))
                    a, b = lobe_margins(vin, q, qb)
                    rows.append([cell, mode, supply, 25, a * 1000, b * 1000, min(a, b) * 1000])
                    with path.with_suffix(".csv").open("w", newline="", encoding="utf-8") as stream:
                        writer = csv.writer(stream)
                        writer.writerow(["vin_v", "q_v", "qb_v"])
                        writer.writerows(zip(vin, q, qb))
    finally:
        model.unlink()
    with (directory / "snm.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["cell", "mode", "supply_v", "temperature_c", "lobe_a_mv", "lobe_b_mv", "snm_mv"])
        writer.writerows(rows)
    print(f"LTspice split-loop VTC and SNM evidence: {directory}")


if __name__ == "__main__":
    main()
