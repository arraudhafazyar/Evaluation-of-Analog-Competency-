#!/usr/bin/env python3
"""DUT-side event logic + measurements, run on ngspice raw traces.

Independent of oracle.py: it does NOT import oracle.py and does NOT read
expected.csv. Readiness is a sample-by-sample state machine on the simulated
VDD (not the analytic breakpoints used by the oracle). ADC values come from the
simulated Cs voltage.

Modes:
  nominal  causal supervisor, all gates
  F1       mutant: reset released only by the RC crossing (RST < 2.5 V)
  F2       mutant: Rs = 10 kOhm (or tacq = 20 ns) while the DUT settle flag is
           taken from the nominal design assumption (always PASS)
  F3       mutant: reference-valid gate bypassed, actual Vref = 3.2 V
  repair   F1 -> causal supervisor; F2 -> keep Rs=10k, tacq = 1 us (contract
           tacq >= 7.27*(Rs+Ron)*Cs); F3 -> reference gate restored
Usage: python3 dut_logic.py <mode> <outdir>
Label: AI-generated (Claude); see AI_record.md.
"""
import csv
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")


def load(tag):
    d = np.loadtxt(os.path.join(RAW, tag + ".csv"), skiprows=1)
    return d


def xings(t, y, lvl):
    s = y - lvl
    idx = np.where((s[:-1] < 0) != (s[1:] < 0))[0]
    out = []
    for i in idx:
        tc = t[i] + s[i] / (s[i] - s[i + 1]) * (t[i + 1] - t[i])
        out.append((tc, "up" if s[i + 1] >= 0 else "down"))
    return out


def supervisor(t, vdd, mode, rst=None):
    """Sample-by-sample readiness FSM on the simulated VDD.

    Threshold crossings of VDD are located by linear interpolation between the
    two samples that bracket them (time origin t=0 = start of VDD ramp), so event
    times are not quantised to the simulator step. Returns arrays sv, clk, rs
    (state at each sample) and an event list [(name, t)].
    """
    sv = np.zeros(len(t), bool)
    clk = np.zeros(len(t), bool)
    rs = np.ones(len(t), bool)
    ev = [("reset_on", float(t[0]))]
    valid, t_since, clk_on, rel = False, None, False, False

    def xt(i, lvl):
        y0, y1 = vdd[i - 1], vdd[i]
        return float(t[i - 1] + (lvl - y0) / (y1 - y0) * (t[i] - t[i - 1])) if i > 0 and y1 != y0 else float(t[i])

    for i in range(len(t)):
        if not valid and vdd[i] >= 4.0:
            valid, t_since = True, xt(i, 4.0)
            ev.append(("supply_valid_on", t_since))
        elif valid and vdd[i] < 3.8:
            tc = xt(i, 3.8)
            valid = False
            ev.append(("supply_valid_off", tc))
            if clk_on:
                ev.append(("clock_ready_off", tc)); clk_on = False
            if rel:
                ev.append(("reset_on", tc)); rel = False
            t_since = None
        sv[i] = valid
        if valid and t[i] >= t_since + 8e-3:
            if not clk_on:
                clk_on = True
                ev.append(("clock_ready_on", t_since + 8e-3))
            if t[i] >= t_since + 10e-3 and not rel:
                rel = True
                ev.append(("reset_off", t_since + 10e-3))
        clk[i] = clk_on
        rs[i] = not rel
        if mode == "F1":
            rs[i] = rst[i] > 2.5          # mutant: RC crossing only
    if mode == "F1":
        ev = [e for e in ev if not e[0].startswith("reset")]
        ev.append(("reset_on", float(t[0])))
        for i in range(1, len(t)):
            if rs[i] != rs[i - 1]:
                y0, y1 = rst[i - 1] - 2.5, rst[i] - 2.5
                tc = float(t[i - 1] + y0 / (y0 - y1) * (t[i] - t[i - 1]))
                ev.append(("reset_on" if rs[i] else "reset_off", tc))
    ev.sort(key=lambda e: e[1])
    return sv, clk, rs, ev


def reset_cases(mode, rows):
    tags = sorted(f[:-4] for f in os.listdir(RAW) if not f.startswith("adc_"))
    for tag in tags:
        d = load(tag)
        t, vdd, v = d[:, 0], d[:, 1], d[:, 2]
        case, cap, variant = tag.rsplit("_", 2)
        cap = cap[1:]
        base = {"kind": "rc", "case": case, "C": cap, "clamp": variant}
        rows.append({**base, "quantity": "rst_max", "value": f"{v.max():.6f}"})
        rows.append({**base, "quantity": "rst_min", "value": f"{v.min():.6f}"})
        for i, (tc, dd) in enumerate(xings(t, v, 2.5)):
            rows.append({**base, "quantity": f"cross2v5_{i+1}_{dd}", "value": f"{tc:.6e}"})
            rows.append({**base, "quantity": f"vdd_at_cross2v5_{i+1}",
                         "value": f"{np.interp(tc, t, vdd):.6f}"})
        if case in ("S3", "S4", "T_restart5ms"):
            te = 0.201
            vr = float(np.interp(te, t, v)); vd = float(np.interp(te, t, vdd))
            rows.append({**base, "quantity": "v_cap_at_event", "value": f"{vd-vr:.6f}"})
            rows.append({**base, "quantity": "rst_at_event", "value": f"{vr:.6f}"})
            t_rise = {"S3": te + 6.1e-3, "S4": te + 20.1e-3, "T_restart5ms": te + 5.1e-3}[case]
            vr2 = float(np.interp(t_rise, t, v)); vd2 = float(np.interp(t_rise, t, vdd))
            rows.append({**base, "quantity": "v_cap_before_recovery", "value": f"{vd2-vr2:.6f}"})
            rows.append({**base, "quantity": "rst_min_after_event", "value": f"{v[t > te].min():.6f}"})
            rows.append({**base, "quantity": "rst_peak_after_recovery", "value": f"{v[t >= t_rise].max():.6f}"})
        # readiness only once per profile (C=10u ideal) except F1 which depends on RC
        if (cap == "10u" and variant == "ideal") or mode == "F1":
            sv, clk, rs, ev = supervisor(t, vdd, mode, v)
            for name, te_ in ev:
                rows.append({"kind": "readiness", "case": case,
                             "C": cap if mode == "F1" else "-",
                             "clamp": variant if mode == "F1" else "-",
                             "quantity": name, "value": f"{te_:.6e}"})
            # property check (R01): reset must be active whenever supply is not valid
            # or clock not ready or hold not met. Count violating samples.
            ok_release = np.zeros(len(t), bool)
            vstate, tsince = False, None
            for i in range(len(t)):
                if not vstate and vdd[i] >= 4.0:
                    y0, y1 = vdd[i - 1], vdd[i]
                    tsince = t[i - 1] + (4.0 - y0) / (y1 - y0) * (t[i] - t[i - 1]) if i else t[i]
                    vstate = True
                elif vstate and vdd[i] < 3.8:
                    vstate, tsince = False, None
                ok_release[i] = vstate and (t[i] - tsince) >= 10e-3 - 1e-9
            bad = (~rs) & (~ok_release)
            # duration-weighted (samples are non-uniform)
            dt = np.diff(t, append=t[-1])
            meaningful = bad & (vdd >= 1.0)   # ASSUMPTION: below 1 V no logic runs
            pfx = {"kind": "property", "case": case,
                   "C": cap if mode == "F1" else "-",
                   "clamp": variant if mode == "F1" else "-"}
            rows.append({**pfx, "quantity": "early_release_duration_s",
                         "value": f"{(dt*meaningful).sum():.6e}"})
            idx = np.where(meaningful)[0]
            if len(idx):
                rows.append({**pfx, "quantity": "first_violation_t", "value": f"{t[idx[0]]:.6e}"})
                rows.append({**pfx, "quantity": "vdd_at_first_violation",
                             "value": f"{vdd[idx[0]]:.6f}"})
                rows.append({**pfx, "quantity": "rst_at_first_violation",
                             "value": f"{v[idx[0]]:.6f}"})


def adc_cases(mode, rows):
    for f in sorted(os.listdir(RAW)):
        if not f.startswith("adc_"):
            continue
        tag = f[:-4]
        _, rs, cs, vin = tag.split("_")
        vin_f = float(vin[3:])
        d = load(tag)
        t, vcs = d[:, 0], d[:, 1]
        tacqs = [20e-9, 100e-9, 200e-9, 1e-6]
        vrefs = [3.3, 3.2]
        for tacq in tacqs:
            vs = float(np.interp(tacq, t, vcs))
            for vref_actual in vrefs:
                lsb = vref_actual / 1024
                code = min(max(int(math.floor(vs / vref_actual * 1024)), 0), 1023)
                v_rec = (code + 0.5) * 3.3 / 1024        # firmware assumes 3.3 V
                resid = abs(vin_f - vs)                  # DUT knows its own source setpoint
                settle = resid <= 0.5 * lsb
                if mode == "F2":
                    settle = True                         # mutant: nominal-design assumption
                ref_ok = abs(vref_actual - 3.3) <= 5e-3
                if mode == "F3":
                    ref_ok = True                         # mutant: gate bypassed
                valid = settle and ref_ok
                dec = ("HIGH" if v_rec >= 1.5 else "LOW") if valid else "INVALID"
                case = f"Rs{rs[2:]}_t{int(round(tacq*1e9))}ns_Vref{vref_actual}_Vin{vin_f}"
                if cs != "Cs10p":
                    case = f"T_Cs20p_Rs{rs[2:]}_t{int(round(tacq*1e9))}ns_Vref{vref_actual}_Vin{vin_f}"
                base = {"kind": "adc", "case": case, "C": "-", "clamp": "-"}
                for q, val in (("v_sampled", vs), ("residual_V", resid),
                               ("residual_lsb", resid / lsb), ("settle_pass", settle),
                               ("ref_valid", ref_ok), ("code", code), ("v_rec", v_rec),
                               ("rec_error_V", v_rec - vin_f),
                               ("data_valid", valid), ("decision", dec)):
                    rows.append({**base, "quantity": q, "value": val})


def sample_before_readiness(rows):
    """Request one ADC sample at t = 5 ms in S1 (reset still active)."""
    d = load("S1_C10u_ideal")
    t, vdd, v = d[:, 0], d[:, 1], d[:, 2]
    sv, clk, rs, _ = supervisor(t, vdd, "nominal", v)
    i = int(np.searchsorted(t, 5e-3))
    ready = sv[i] and clk[i] and not rs[i]
    rows.append({"kind": "adc", "case": "before_readiness", "C": "-", "clamp": "-",
                 "quantity": "decision", "value": "INVALID" if not ready else "VALID?"})


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "nominal"
    outdir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "logs", "nominal")
    os.makedirs(outdir, exist_ok=True)
    rows = []
    reset_cases("F1" if mode == "F1" else mode, rows)
    adc_cases(mode, rows)
    sample_before_readiness(rows)
    p = os.path.join(outdir, f"dut_results_{mode}.csv")
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["kind", "case", "C", "clamp", "quantity", "value"])
        w.writeheader()
        w.writerows(rows)
    print(f"dut_logic[{mode}]: {len(rows)} rows -> {os.path.relpath(p, HERE)}")


if __name__ == "__main__":
    main()
