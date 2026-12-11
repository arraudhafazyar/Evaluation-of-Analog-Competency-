#!/usr/bin/env python3
"""AEIDC-FZ-01 independent oracle.

Built ONLY from the equations in requirements.md (KCL of the RC reset, the
R01 readiness rules, the R03 settling/quantizer rules). It never reads SPICE
output or DUT data. It writes expected.csv and expected_traces/*.csv BEFORE any
DUT run (see run.sh order).

Time origin: t = 0 s is the instant VDD starts rising from 0 V.
Label: AI-generated (Claude) after the user's request; see AI_record.md.
"""
import csv
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------- R01 / R02 parameters (teaching model) ----------------
VDD_NOM = 5.0
V_VALID_ON = 4.0      # supply becomes valid at VDD >= 4.0 V
V_VALID_OFF = 3.8     # supply becomes invalid at VDD < 3.8 V
T_CLK = 8e-3          # clock-ready after 8 ms of continuous valid supply
T_HOLD = 2e-3         # extra reset hold after clock-ready
R_RST = 10e3
C_LIST = {"10u": 10e-6, "100u": 100e-6}
V_TH_RST = 2.5        # fixed teaching observation threshold
V_CLAMP = -0.7        # MODEL-ASSUMED ideal negative clamp (label: assumption)

# ---------------- R03 / R04 parameters ----------------
VREF_NOM = 3.3
VREF_TOL = 5e-3
NBITS = 10
NCODES = 2 ** NBITS
CS = 10e-12
RON = 200.0
V_DECISION = 1.5

# Event time of S3/S4: rail is nominal at 1 ms, events start 200 ms later.
T_EVENT = 0.201


def profiles():
    """VDD piecewise-linear profiles: list of (t, v) breakpoints + sim end."""
    up = [(0.0, 0.0), (1e-3, 5.0)]
    return {
        "S1": (up, 1.2),
        "S2": ([(0.0, 0.0), (0.1, 5.0)], 1.5),
        "S3": (up + [(T_EVENT, 5.0), (T_EVENT + 0.1e-3, 3.0),
                     (T_EVENT + 6.1e-3, 3.0), (T_EVENT + 6.2e-3, 5.0)], 1.2),
        "S4": (up + [(T_EVENT, 5.0), (T_EVENT + 0.1e-3, 0.0),
                     (T_EVENT + 20.1e-3, 0.0), (T_EVENT + 21.1e-3, 5.0)], 1.8),
        # transfer variants (mentor picks one; prepared, not frozen predictions)
        "T_ramp40ms": ([(0.0, 0.0), (0.04, 5.0)], 1.2),
        "T_restart5ms": (up + [(T_EVENT, 5.0), (T_EVENT + 0.1e-3, 0.0),
                               (T_EVENT + 5.1e-3, 0.0), (T_EVENT + 6.1e-3, 5.0)], 1.8),
    }


def vdd_at(bp, t):
    xs = [p[0] for p in bp]
    ys = [p[1] for p in bp]
    return np.interp(t, xs, ys)


def rc_reset_trace(bp, t_end, C, clamp=False, h=2e-6):
    """Exact per-step solution of C*d(VDD-v)/dt = v/R on a PWL VDD.

    On a linear VDD segment with slope k:  v(t+h) = v e^{-h/tau} + k tau (1-e^{-h/tau}).
    Grid is aligned to every breakpoint so the update is exact for the ideal model.
    Clamp variant: ideal diode, v >= V_CLAMP (assumption).
    """
    tau = R_RST * C
    grid = [0.0]
    pts = [p[0] for p in bp] + [t_end]
    for a, b in zip(pts[:-1], pts[1:]):
        if b <= a:
            continue
        n = max(1, int(round((b - a) / h)))
        # finer steps on fast edges (< 2 ms long)
        if b - a < 2e-3:
            n = max(n, 200)
        grid.extend(list(np.linspace(a, b, n + 1)[1:]))
    t = np.array(grid)
    vdd = vdd_at(bp, t)
    v = np.zeros_like(t)
    for i in range(1, len(t)):
        dt = t[i] - t[i - 1]
        k = (vdd[i] - vdd[i - 1]) / dt if dt > 0 else 0.0
        e = math.exp(-dt / tau)
        v[i] = v[i - 1] * e + k * tau * (1 - e)
        if clamp and v[i] < V_CLAMP:
            v[i] = V_CLAMP
    return t, vdd, v


def crossings(t, y, level):
    """Linear-interpolated crossings of `level`; returns list of (t, 'up'|'down')."""
    out = []
    s = y - level
    for i in range(1, len(t)):
        if s[i - 1] < 0 <= s[i] or s[i - 1] >= 0 > s[i]:
            frac = s[i - 1] / (s[i - 1] - s[i])
            tc = t[i - 1] + frac * (t[i] - t[i - 1])
            out.append((tc, "up" if s[i] >= 0 else "down"))
    return out


def readiness_events(bp, t_end):
    """Causal supervisor computed analytically from the PWL breakpoints.

    Returns list of dicts with times when supply_valid/clock_ready/reset change.
    """
    events = []
    valid = False
    t_valid_since = None
    segs = list(zip(bp[:-1], bp[1:])) + [((bp[-1][0], bp[-1][1]), (t_end, bp[-1][1]))]
    for (t0, v0), (t1, v1) in segs:
        if t1 <= t0:
            continue
        # VDD is monotonic on each linear segment.
        if v1 >= v0:   # rising or flat: only invalid -> valid at 4.0 V
            if not valid and v1 >= V_VALID_ON:
                tc = t0 if v0 >= V_VALID_ON else t0 + (V_VALID_ON - v0) / (v1 - v0) * (t1 - t0)
                valid, t_valid_since = True, tc
                events.append(("supply_valid", tc, 1))
        else:          # falling: only valid -> invalid below 3.8 V
            if valid and v1 < V_VALID_OFF:
                tc = t0 if v0 < V_VALID_OFF else t0 + (V_VALID_OFF - v0) / (v1 - v0) * (t1 - t0)
                events.append(("supply_valid", tc, 0))
                valid = False
    # build clock/reset from valid intervals
    sv = [(t, s) for name, t, s in events if name == "supply_valid"]
    out = []
    reset_state = 1
    out.append({"signal": "reset", "t": 0.0, "value": 1})
    for i, (t, s) in enumerate(sv):
        out.append({"signal": "supply_valid", "t": t, "value": s})
        if s == 1:
            t_next_invalid = sv[i + 1][0] if i + 1 < len(sv) else math.inf
            t_clk = t + T_CLK
            if t_clk < t_next_invalid and t_clk <= t_end:
                out.append({"signal": "clock_ready", "t": t_clk, "value": 1})
                t_rel = t_clk + T_HOLD
                if t_rel < t_next_invalid and t_rel <= t_end:
                    out.append({"signal": "reset", "t": t_rel, "value": 0})
                    reset_state = 0
        else:
            # invalid: clock-ready to 0 (if it was 1) and reset re-asserted
            if any(e["signal"] == "clock_ready" and e["value"] == 1 and e["t"] < t for e in out):
                out.append({"signal": "clock_ready", "t": t, "value": 0})
            if reset_state == 0:
                out.append({"signal": "reset", "t": t, "value": 1})
                reset_state = 1
    out.sort(key=lambda e: e["t"])
    return out


# ---------------- ADC ----------------
def lsb(vref):
    return vref / NCODES


def adc_expected(v_prev, v_target, rs, tacq, vref_actual, cs=CS, ron=RON,
                 vref_assumed=VREF_NOM, ready=True):
    tau = (rs + ron) * cs
    v_s = v_target + (v_prev - v_target) * math.exp(-tacq / tau)
    resid = abs(v_target - v_s)
    settle_pass = resid <= 0.5 * lsb(vref_actual)
    ref_valid = abs(vref_actual - VREF_NOM) <= VREF_TOL
    code = int(math.floor(v_s / vref_actual * NCODES))
    code = min(max(code, 0), NCODES - 1)
    v_rec = (code + 0.5) * vref_assumed / NCODES
    data_valid = bool(ready and ref_valid and settle_pass)
    if data_valid:
        decision = "HIGH" if v_rec >= V_DECISION else "LOW"
    else:
        decision = "INVALID"
    # oracle truth comes from the TARGET input, never from DUT data
    truth = "HIGH" if v_target >= V_DECISION else "LOW"
    # error budget at this input: 0.5 LSB quantization + 0.5 LSB settling
    # + allowed reference error (5 mV / 3.3 V gain error)
    budget = 0.5 * lsb(VREF_NOM) + 0.5 * lsb(VREF_NOM) + v_target * VREF_TOL / VREF_NOM
    ambiguous = abs(v_target - V_DECISION) <= budget
    t_req = tau * math.log(abs(v_target - v_prev) / (0.5 * lsb(vref_actual))) \
        if abs(v_target - v_prev) > 0.5 * lsb(vref_actual) else 0.0
    return {
        "tau_s": tau, "v_sampled": v_s, "residual_V": resid,
        "residual_lsb": resid / lsb(vref_actual), "settle_pass": settle_pass,
        "ref_valid": ref_valid, "code": code, "v_rec": v_rec,
        "rec_error_V": v_rec - v_target, "data_valid": data_valid,
        "decision": decision, "truth": truth, "ambiguous": ambiguous,
        "budget_V": budget, "tacq_required_s": t_req,
    }


ADC_TARGETS = [2.8, 1.52, 1.505, 1.50, 1.498, 1.47, 1.45]
ADC_RS = [1e3, 10e3, 100e3]
ADC_TACQ = [20e-9, 100e-9, 200e-9, 1e-6]
ADC_VREF = [3.3, 3.2]
V_PREV = 0.5


def main():
    os.makedirs(os.path.join(HERE, "expected_traces"), exist_ok=True)
    rows = []
    for sname, (bp, t_end) in profiles().items():
        ev = readiness_events(bp, t_end)
        for e in ev:
            rows.append({"kind": "readiness", "case": sname, "C": "-", "clamp": "-",
                         "quantity": e["signal"] + ("_on" if e["value"] else "_off"),
                         "value": f"{e['t']:.6e}", "unit": "s"})
        for cname, C in C_LIST.items():
            for clamp in (False, True):
                t, vdd, v = rc_reset_trace(bp, t_end, C, clamp)
                tag = f"{sname}_C{cname}_{'clamp' if clamp else 'ideal'}"
                with open(os.path.join(HERE, "expected_traces", tag + ".csv"), "w", newline="") as f:
                    w = csv.writer(f)
                    w.writerow(["t_s", "vdd_V", "rst_V"])
                    step = max(1, len(t) // 20000)
                    for i in range(0, len(t), step):
                        w.writerow([f"{t[i]:.9e}", f"{vdd[i]:.6f}", f"{v[i]:.6f}"])
                base = {"kind": "rc", "case": sname, "C": cname,
                        "clamp": "clamp" if clamp else "ideal"}
                rows.append({**base, "quantity": "rst_max", "value": f"{v.max():.6f}", "unit": "V"})
                rows.append({**base, "quantity": "rst_min", "value": f"{v.min():.6f}", "unit": "V"})
                for i, (tc, d) in enumerate(crossings(t, v, V_TH_RST)):
                    rows.append({**base, "quantity": f"cross2v5_{i+1}_{d}",
                                 "value": f"{tc:.6e}", "unit": "s"})
                    rows.append({**base, "quantity": f"vdd_at_cross2v5_{i+1}",
                                 "value": f"{vdd_at(bp, tc):.6f}", "unit": "V"})
                if sname in ("S3", "S4", "T_restart5ms"):
                    i0 = np.searchsorted(t, T_EVENT)
                    vc0 = vdd[i0] - v[i0]
                    rows.append({**base, "quantity": "v_cap_at_event", "value": f"{vc0:.6f}", "unit": "V"})
                    rows.append({**base, "quantity": "rst_at_event", "value": f"{v[i0]:.6f}", "unit": "V"})
                    win = t > T_EVENT
                    # charge state at start of recovery edge
                    t_rise = bp[-2][0]
                    j = np.searchsorted(t, t_rise)
                    rows.append({**base, "quantity": "v_cap_before_recovery",
                                 "value": f"{vdd[j]-v[j]:.6f}", "unit": "V"})
                    rows.append({**base, "quantity": "rst_min_after_event",
                                 "value": f"{v[win].min():.6f}", "unit": "V"})
                    after = t >= t_rise
                    rows.append({**base, "quantity": "rst_peak_after_recovery",
                                 "value": f"{v[after].max():.6f}", "unit": "V"})
    # ADC expected
    for rs in ADC_RS:
        for tacq in ADC_TACQ:
            for vref in ADC_VREF:
                for vt in ADC_TARGETS:
                    r = adc_expected(V_PREV, vt, rs, tacq, vref)
                    case = f"Rs{int(rs/1e3)}k_t{int(round(tacq*1e9))}ns_Vref{vref}_Vin{vt}"
                    for q in ("v_sampled", "residual_V", "residual_lsb", "settle_pass",
                              "ref_valid", "code", "v_rec", "rec_error_V", "data_valid",
                              "decision", "truth", "ambiguous", "tacq_required_s"):
                        rows.append({"kind": "adc", "case": case, "C": "-", "clamp": "-",
                                     "quantity": q, "value": r[q], "unit": ""})
    # ADC sample before readiness must be INVALID
    r = adc_expected(V_PREV, 2.8, 1e3, 100e-9, 3.3, ready=False)
    rows.append({"kind": "adc", "case": "before_readiness", "C": "-", "clamp": "-",
                 "quantity": "decision", "value": r["decision"], "unit": ""})
    # Transfer variant Cs=20 pF (prepared)
    for vt in (2.8, 1.52):
        r = adc_expected(V_PREV, vt, 1e3, 100e-9, 3.3, cs=20e-12)
        for q in ("residual_V", "residual_lsb", "settle_pass", "decision", "tacq_required_s"):
            rows.append({"kind": "adc", "case": f"T_Cs20p_Vin{vt}", "C": "-", "clamp": "-",
                         "quantity": q, "value": r[q], "unit": ""})
    with open(os.path.join(HERE, "expected.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["kind", "case", "C", "clamp", "quantity", "value", "unit"])
        w.writeheader()
        w.writerows(rows)
    print(f"oracle: wrote expected.csv ({len(rows)} rows) and expected_traces/")


if __name__ == "__main__":
    sys.exit(main())
