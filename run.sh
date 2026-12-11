#!/usr/bin/env bash
# AEIDC-FZ-01 — full clean run. All paths relative to this folder.
# Order matters: the oracle writes expected.csv BEFORE any DUT (SPICE) run.
set -euo pipefail
cd "$(dirname "$0")"

echo "== 1. oracle (independent, equations only)"
python3 oracle.py

echo "== 2. SPICE netlists + ngspice runs (DUT analog)"
python3 spice/gen_netlists.py
mkdir -p raw logs/nominal logs/fault logs/repair
( cd spice && for f in *.cir; do ngspice -b "$f" > "../logs/nominal/${f%.cir}.log" 2>&1; done )

echo "== 3. DUT event logic (nominal, mutants F1-F3, repair)"
python3 dut_logic.py nominal logs/nominal
python3 dut_logic.py F1 logs/fault
python3 dut_logic.py F2 logs/fault
python3 dut_logic.py F3 logs/fault
python3 dut_logic.py repair logs/repair

echo "== 4. verification (oracle vs DUT, acceptance, mutants, broken checker)"
python3 verify.py > logs/verify_stdout.txt
cat logs/verification_summary.md

echo "== 5. figures"
python3 plots.py

echo "== 6. manifest"
find . -type f ! -name manifest.sha256 ! -path './.git/*' ! -name '*.pyc' | sort | xargs sha256sum > manifest.sha256
echo "done"
