#!/usr/bin/env python3
"""Compare oracle (expected.csv) vs DUT (ngspice + dut_logic) and run acceptance,
mutant detection, repair regression and a deliberately broken checker.

Tolerances are fixed here BEFORE comparison (see requirements.md section 6).
Writes comparison.csv and logs/verification_summary.md.
Label: AI-generated (Claude); see AI_record.md.
"""
import csv
import math
import os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))

TOL = {
    "rc_ideal_V": 0.010,          # V
    "rc_ideal_t_abs": 25e-6,      # s
    "rc_ideal_t_rel": 0.002,
    "rc_clamp_V": 0.15,           # model boundary: ideal clamp vs diode
    "rc_clamp_t_rel": 0.03,
    "ready_t": 25e-6,             # s  (DUT sample step 20 us)
    "adc_v": 1e-4,                # V  (~0.03 LSB)
}


def load(path):
    d = {}
    with open(path) as f:
        for r in csv.DictReader(f):
            d[(r["kind"], r["case"], r["C"], r["clamp"], r["quantity"])] = r["value"]
    return d


def fnum(x):
    try:
        return float(x)
    except ValueError:
        return None


def compare(exp, dut, mode_label):
    rows = []
    for key, ev in exp.items():
        kind, case, C, clamp, q = key
        if key not in dut:
            if kind == "adc" and case.startswith("T_Cs20p"):
                continue
            if kind == "adc" and q in ("truth", "ambiguous", "tacq_required_s"):
                continue
            rows.append([mode_label, *key, ev, "MISSING", "", "", "BLOCKED"])
            continue
        dv = dut[key]
        a, b = fnum(ev), fnum(dv)
        if a is not None and b is not None and kind != "adc" or (kind == "adc" and q in ("v_sampled", "residual_V", "v_rec", "residual_lsb")):
            a, b = float(ev), float(dv)
            if kind == "readiness":
                tol = TOL["ready_t"]
            elif kind == "rc" and q.startswith(("cross", )):
                tol = (max(TOL["rc_ideal_t_abs"], TOL["rc_ideal_t_rel"] * abs(a)) if clamp == "ideal"
                       else max(TOL["rc_ideal_t_abs"], TOL["rc_clamp_t_rel"] * abs(a)))
            elif kind == "rc":
                tol = TOL["rc_ideal_V"] if clamp == "ideal" else TOL["rc_clamp_V"]
            elif q == "residual_lsb":
                tol = TOL["adc_v"] / (3.3 / 1024) + 0.01 * abs(a)
            else:
                tol = TOL["adc_v"]
            err = b - a
            status = "PASS" if abs(err) <= tol else "FAIL"
            rows.append([mode_label, *key, f"{a:.6g}", f"{b:.6g}", f"{err:.3g}", f"{tol:.3g}", status])
        else:
            status = "PASS" if str(ev) == str(dv) else "FAIL"
            rows.append([mode_label, *key, ev, dv, "", "exact", status])
    # DUT events that the oracle did not predict (extra edges) -> FAIL
    for key in dut:
        if key[0] == "readiness" and key not in exp:
            rows.append([mode_label, *key, "NOT_EXPECTED", dut[key], "", "", "FAIL"])
    return rows


def adc_contract_violations(exp, dut):
    """Acceptance: every DUT sample marked valid must meet residual + Vref contract
    as judged by the ORACLE (not by the DUT's own flags)."""
    out = []
    for key, val in dut.items():
        kind, case, C, clamp, q = key
        if kind != "adc" or q != "data_valid" or val != "True" or case.startswith("T_"):
            continue
        k = lambda qq: exp.get((kind, case, C, clamp, qq))
        if k("settle_pass") != "True" or k("ref_valid") != "True":
            out.append((case, k("settle_pass"), k("ref_valid"),
                        dut[(kind, case, C, clamp, "decision")], k("truth")))
    return out


def wrong_decisions(exp, dut):
    out = []
    for key, val in dut.items():
        kind, case, C, clamp, q = key
        if kind == "adc" and q == "decision" and val in ("HIGH", "LOW") and not case.startswith("T_"):
            truth = exp.get((kind, case, C, clamp, "truth"))
            amb = exp.get((kind, case, C, clamp, "ambiguous"))
            if truth and val != truth and amb != "True":
                out.append((case, val, truth))
    return out


def early_release(dut):
    return {k[1:4]: float(v) for k, v in dut.items()
            if k[0] == "property" and k[4] == "early_release_duration_s"}


def broken_checker_settle(exp_row_case):
    """MUTANT CHECKER: reads tacq in microseconds instead of nanoseconds."""
    # case like Rs10k_t100ns_Vref3.3_Vin1.52
    parts = exp_row_case.split("_")
    rs = float(parts[0][2:-1]) * 1e3
    tacq_wrong = float(parts[1][1:-2]) * 1e-6      # BUG: should be 1e-9
    vin = float(parts[3][3:])
    vref = float(parts[2][4:])
    tau = (rs + 200) * 10e-12
    resid = abs(vin - 0.5) * math.exp(-tacq_wrong / tau)
    return resid <= 0.5 * vref / 1024


def main():
    exp = load(os.path.join(HERE, "expected.csv"))
    duts = {
        "nominal": load(os.path.join(HERE, "logs/nominal/dut_results_nominal.csv")),
        "F1": load(os.path.join(HERE, "logs/fault/dut_results_F1.csv")),
        "F2": load(os.path.join(HERE, "logs/fault/dut_results_F2.csv")),
        "F3": load(os.path.join(HERE, "logs/fault/dut_results_F3.csv")),
        "repair": load(os.path.join(HERE, "logs/repair/dut_results_repair.csv")),
    }
    comp = compare(exp, duts["nominal"], "nominal")
    with open(os.path.join(HERE, "comparison.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["mode", "kind", "case", "C", "clamp", "quantity",
                    "oracle", "dut", "error", "tolerance", "status"])
        w.writerows(comp)
    cnt = defaultdict(int)
    fails = []
    for r in comp:
        cnt[(r[1], r[4] if r[1] == "rc" else "-", r[-1])] += 1
        if r[-1] != "PASS":
            fails.append(r)

    L = ["# Verification summary (auto-generated by verify.py)", ""]
    L.append("## 1. Oracle vs DUT (nominal)")
    L.append("| kind | variant | PASS | FAIL | BLOCKED |")
    L.append("|---|---|---|---|---|")
    for kind, var in sorted({(k[0], k[1]) for k in cnt}):
        L.append(f"| {kind} | {var} | {cnt[(kind,var,'PASS')]} | {cnt[(kind,var,'FAIL')]} | {cnt[(kind,var,'BLOCKED')]} |")
    if fails:
        L.append("")
        L.append("Non-PASS rows (first 25):")
        L.append("")
        L.append("| case | C | clamp | quantity | oracle | dut | error | tol | status |")
        L.append("|---|---|---|---|---|---|---|---|---|")
        for r in fails[:25]:
            L.append("| " + " | ".join(str(x) for x in [r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[10]]) + " |")

    L += ["", "## 2. Acceptance checks"]
    er = early_release(duts["nominal"])
    L.append(f"- Reset release before R01 conditions (nominal supervisor): "
             f"{'PASS (0 s in all profiles)' if all(v == 0 for v in er.values()) else 'FAIL'}")
    v_nom = adc_contract_violations(exp, duts["nominal"])
    L.append(f"- Valid ADC samples violating residual/Vref contract (nominal): {len(v_nom)} -> "
             f"{'PASS' if not v_nom else 'FAIL'}")
    wd_nom = wrong_decisions(exp, duts["nominal"])
    L.append(f"- Wrong valid decisions outside ambiguity band (nominal): {len(wd_nom)} -> "
             f"{'PASS' if not wd_nom else 'FAIL'}")
    inv = duts["nominal"].get(("adc", "Rs1k_t100ns_Vref3.2_Vin2.8", "-", "-", "decision"))
    L.append(f"- Vref 3.2 V sample decision (must be INVALID, not LOW): {inv}")

    L += ["", "## 3. Mutants (BREAK)"]
    er1 = early_release(duts["F1"])
    worst = sorted(er1.items(), key=lambda x: -x[1])[:6]
    L.append(f"- F1 (reset from RC crossing only): early-release found in "
             f"{sum(1 for v in er1.values() if v > 0)}/{len(er1)} runs -> "
             f"{'DETECTED' if any(v > 0 for v in er1.values()) else 'NOT DETECTED'}")
    for (case, C, cl), v in worst:
        t0 = duts["F1"].get(("property", case, C, cl, "first_violation_t"))
        vd = duts["F1"].get(("property", case, C, cl, "vdd_at_first_violation"))
        L.append(f"  - {case} C={C} {cl}: {v*1e3:.2f} ms released while R01 not met; "
                 f"first at t={float(t0)*1e3:.3f} ms, VDD={float(vd):.2f} V")
    v2 = adc_contract_violations(exp, duts["F2"])
    wd2 = wrong_decisions(exp, duts["F2"])
    L.append(f"- F2 (settle flag from nominal assumption; Rs=10k or tacq=20 ns): "
             f"{len(v2)} valid-but-unsettled samples, {len(wd2)} wrong decisions -> "
             f"{'DETECTED' if v2 else 'NOT DETECTED'}")
    for c in [x for x in v2 if x[0] in ("Rs10k_t100ns_Vref3.3_Vin1.52", "Rs10k_t100ns_Vref3.3_Vin2.8",
                                         "Rs1k_t20ns_Vref3.3_Vin1.52", "Rs1k_t20ns_Vref3.3_Vin2.8")]:
        L.append(f"  - {c[0]}: DUT decision {c[3]}, oracle truth {c[4]}")
    v3 = adc_contract_violations(exp, duts["F3"])
    wd3 = wrong_decisions(exp, duts["F3"])
    L.append(f"- F3 (reference gate bypass, Vref=3.2 V): {len(v3)} valid samples with invalid Vref, "
             f"{len(wd3)} wrong decisions -> {'DETECTED' if v3 else 'NOT DETECTED'}")
    for c in [x for x in v3 if x[0] in ("Rs1k_t100ns_Vref3.2_Vin1.47", "Rs1k_t100ns_Vref3.2_Vin1.45",
                                         "Rs1k_t100ns_Vref3.2_Vin2.8")]:
        L.append(f"  - {c[0]}: DUT decision {c[3]}, oracle truth {c[4]}")

    L += ["", "## 4. Repair regression"]
    er_r = early_release(duts["repair"])
    vr = adc_contract_violations(exp, duts["repair"])
    wr = wrong_decisions(exp, duts["repair"])
    f2rep = duts["repair"].get(("adc", "Rs10k_t1000ns_Vref3.3_Vin1.52", "-", "-", "decision"))
    f2res = duts["repair"].get(("adc", "Rs10k_t1000ns_Vref3.3_Vin1.52", "-", "-", "residual_lsb"))
    L.append(f"- F1 repair (causal supervisor): early release {sum(er_r.values()):.3g} s -> "
             f"{'PASS' if sum(er_r.values()) == 0 else 'FAIL'}")
    L.append(f"- F2 repair (Rs kept 10k, tacq 100 ns -> 1 us): Vin=1.52 V residual "
             f"{float(f2res):.3f} LSB, decision {f2rep} -> "
             f"{'PASS' if f2rep == 'HIGH' else 'FAIL'}")
    L.append(f"- F3 repair (gate restored): valid-but-contract-violating samples {len(vr)}, "
             f"wrong decisions {len(wr)} -> {'PASS' if not vr and not wr else 'FAIL'}")
    comp_r = compare(exp, duts["repair"], "repair")
    nfail = sum(1 for r in comp_r if r[-1] != "PASS" and r[1] != "rc")
    L.append(f"- Regression S1-S5 vs oracle (readiness + ADC rows): non-PASS = {nfail}")

    L += ["", "## 5. Mutant checker (independent-verification check)"]
    miss = []
    for c in v2:
        if broken_checker_settle(c[0]):
            miss.append(c[0])
    L.append(f"- Broken checker (tacq read in us instead of ns) declares {len(miss)}/{len(v2)} "
             f"F2 violations as 'settled' -> mismatch with correct checker: "
             f"{'SHOWN' if miss else 'none'}")
    if miss:
        L.append(f"  - example: {miss[0]}")
    with open(os.path.join(HERE, "logs", "verification_summary.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
