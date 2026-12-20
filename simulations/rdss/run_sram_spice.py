#!/usr/bin/env python3
"""Run active-mode 14T-RDSS LTspice checks and export measured results."""

import argparse
import csv
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


CIRCUIT_DIR = Path(__file__).resolve().parent
TEMPERATURES_C = (25, 50, 75, 90, 110)
MEASUREMENT = re.compile(r"^([a-z_][a-z_0-9]*)(?:[ \t]*:[^=\r\n]+)?[ \t]*=[ \t]*([-+\d.eE]+)(?=[ \t]+(?:at|from)\b)", re.M | re.I)


def run_case(executable, model, output_dir, temperature, schematic=False):
    case_dir = output_dir / f"active_{temperature}C"
    case_dir.mkdir()
    source = "14t_rdss_active.asc" if schematic else "14t_rdss_active.cir"
    template = (CIRCUIT_DIR / "netlists" / source).read_text(encoding="ascii")
    input_file = case_dir / source
    input_file.write_text(template.replace(".param DUT_TEMP=25", f".param DUT_TEMP={temperature}"), encoding="ascii")
    model_copy = case_dir / ("45nm_HP_rdss.lib" if schematic else "45nm_HP.pm")
    if schematic:
        # LTspice supplies built-in models named NMOS and PMOS for stock symbols.
        # Use unique PTM aliases and leave the model parameters intact.
        model_text = model.read_text(encoding="ascii")
        model_text, renamed = re.subn(r"^(\.model\s+)(nmos|pmos)\b",
                                      lambda match: match[1] + "RDSS_" + match[2].upper(),
                                      model_text, flags=re.M | re.I)
        if renamed != 2:
            raise ValueError("PTM file must contain one NMOS and one PMOS model")
        model_copy.write_text(model_text, encoding="ascii")
    else:
        shutil.copyfile(model, model_copy)
        shutil.copyfile(CIRCUIT_DIR / "netlists/14t_rdss.sub", case_dir / "14t_rdss.sub")
    try:
        deck = input_file
        if schematic:
            subprocess.run([executable, "-b", "-netlist", str(input_file)], cwd=case_dir, check=True, timeout=60)
            deck = input_file.with_suffix(".net")
        subprocess.run([executable, "-b", "-run", str(deck)], cwd=case_dir, check=True, timeout=60)
    finally:
        model_copy.unlink()

    log = deck.with_suffix(".log")
    values = read_measurements(log)

    for phase, expected in (("initial", 1), ("written_zero", 0), ("read_zero", 0),
                            ("written_one", 1), ("read_one", 1)):
        q, qb = values[f"q_{phase}"], values[f"qb_{phase}"]
        high, low = (q, qb) if expected else (qb, q)
        if high < 0.9 or low > 0.1:
            raise RuntimeError(f"{temperature} C {phase}: invalid stored state Q={q:g}, QB={qb:g}")
    if min(values["rbl_precharged"], values["rbl_read_zero"]) < 0.9 or values["rbl_read_one"] > 0.1:
        raise RuntimeError(f"{temperature} C: invalid RBL precharge or read levels in {log}")
    delay = values["read_delay"]
    if not 0 < delay <= 1e-9:
        raise RuntimeError(f"{temperature} C: RBL did not cross its sensing threshold during read")
    return {"temperature_c": temperature, "read_delay_ps": delay * 1e12, **values}


def read_measurements(log):
    data = log.read_bytes()
    encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8"
    content = data.decode(encoding, errors="replace")
    if re.search(r"floating|multiple definitions|level 1 MOSFET|measurement.*fail|^error", content, re.I | re.M):
        raise RuntimeError(f"LTspice reported an invalid setup or measurement in {log}")
    values = {}
    for name, value in MEASUREMENT.findall(content):
        values[name.lower()] = float(value)

    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    local = Path(os.environ.get("LOCALAPPDATA", ".")) / "Programs/ADI/LTspice/LTspice.exe"
    parser.add_argument("--ltspice", default=os.environ.get("LTSPICE_BIN", str(local) if local.is_file() else "LTspice"))
    local_model = Path(__file__).resolve().parents[2] / "local-inputs/models/45nm_HP.pm"
    default_model = local_model if local_model.is_file() else Path("C:/SSHTA_Sim/models/45nm_HP.pm")
    parser.add_argument("--model", type=Path, default=os.environ.get("PTM_MODEL", str(default_model)))
    parser.add_argument("--output-dir", type=Path, default=CIRCUIT_DIR / "results")
    parser.add_argument("--all", action="store_true", help="Run the full active-mode temperature sweep (default).")
    parser.add_argument("--schematic", action="store_true", help="Generate and simulate the netlist from the graphical LTspice sheet.")
    args = parser.parse_args()
    executable = shutil.which(args.ltspice)
    if executable is None:
        parser.error("LTspice is unavailable. Set LTSPICE_BIN or use --ltspice.")
    if not args.model.is_file():
        parser.error("45 nm PTM model is unavailable. Set PTM_MODEL or use --model.")
    model = args.model.resolve()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    run_dir = Path(tempfile.mkdtemp(prefix="rdss_active_", dir=args.output_dir.resolve()))
    try:
        rows = [run_case(executable, model, run_dir, temp, args.schematic) for temp in TEMPERATURES_C]
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError) as error:
        parser.exit(1, f"SRAM characterization failed: {error}\nRun files: {run_dir}\n")
    with (run_dir / "active_read.csv").open("w", newline="", encoding="utf-8") as output:
        fields = ["temperature_c", "read_delay_ps", "rbl_read_zero", "rbl_read_one",
                  "rbl_precharged", "q_initial", "qb_initial", "q_written_zero",
                  "qb_written_zero", "q_read_zero", "qb_read_zero", "q_written_one",
                  "qb_written_one", "q_read_one", "qb_read_one"]
        writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    (run_dir / "ptm_sha256.txt").write_text(hashlib.sha256(model.read_bytes()).hexdigest() + "\n", encoding="ascii")
    for row in rows:
        print(f"{row['temperature_c']:3} C: both writes and reads passed; read delay {row['read_delay_ps']:.3f} ps")
    print(f"LTspice logs, waveforms and metrics: {run_dir}")


if __name__ == "__main__":
    main()
