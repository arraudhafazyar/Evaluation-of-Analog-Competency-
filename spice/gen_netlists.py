#!/usr/bin/env python3
"""Generate ngspice netlists for the DUT runs (reset RC and ADC sampling).

The netlists only describe circuits + stimulus. They contain NO reset waveform
(no PWL on RST): RST is produced by the RC network itself. Readiness/reset
logic is computed separately by dut_logic.py from the simulated VDD trace.
Label: AI-generated (Claude); see AI_record.md.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "raw")
T_EVENT = 0.201

PROFILES = {
    "S1": ("0 0 1m 5", 1.2),
    "S2": ("0 0 100m 5", 1.5),
    "S3": (f"0 0 1m 5 {T_EVENT} 5 {T_EVENT+0.1e-3:.6f} 3 {T_EVENT+6.1e-3:.6f} 3 {T_EVENT+6.2e-3:.6f} 5", 1.2),
    "S4": (f"0 0 1m 5 {T_EVENT} 5 {T_EVENT+0.1e-3:.6f} 0 {T_EVENT+20.1e-3:.6f} 0 {T_EVENT+21.1e-3:.6f} 5", 1.8),
    "T_ramp40ms": ("0 0 40m 5", 1.2),
    "T_restart5ms": (f"0 0 1m 5 {T_EVENT} 5 {T_EVENT+0.1e-3:.6f} 0 {T_EVENT+5.1e-3:.6f} 0 {T_EVENT+6.1e-3:.6f} 5", 1.8),
}
CAPS = {"10u": "10u", "100u": "100u"}

RESET_TMPL = """* AEIDC-FZ-01 reset RC  {name}  C={cap}  {variant}
* Teaching model, 5 V rail, not a silicon/pin model.
VDD vdd 0 PWL({pwl})
C1 vdd rst {cap}
R1 rst 0 10k
{clamp}
.options reltol=1e-6 abstol=1e-12 vntol=1e-7
.tran 2u {tend} 0 {maxstep}
.control
set wr_singlescale
set wr_vecnames
run
wrdata {out} v(vdd) v(rst)
quit
.endc
.end
"""

ADC_TMPL = """* AEIDC-FZ-01 ADC acquisition  Rs={rs}  Vin={vin}  Cs={cs}
* Source (ideal) -> Rsource -> Ron (switch closed at t=0) -> Cs (pre-charged 0.5 V)
VIN src 0 DC {vin}
RS src sw {rs}
RON sw cs 200
CS cs 0 {cs} IC=0.5
.options reltol=1e-7 abstol=1e-15 vntol=1e-9
.tran 0.1n 1.2u 0 0.1n uic
.control
set wr_singlescale
set wr_vecnames
run
wrdata {out} v(cs)
quit
.endc
.end
"""

ADC_TARGETS = [2.8, 1.52, 1.505, 1.50, 1.498, 1.47, 1.45]
ADC_RS = {"1k": "1k", "10k": "10k", "100k": "100k"}


def main():
    os.makedirs(OUT, exist_ok=True)
    made = []
    for name, (pwl, tend) in PROFILES.items():
        for cname, cap in CAPS.items():
            for variant in ("ideal", "clamp"):
                tag = f"{name}_C{cname}_{variant}"
                clamp = ("D1 0 rst DCLAMP\n.model DCLAMP D(IS=1e-12 N=1 RS=0.1)"
                         if variant == "clamp" else "* no clamp (ideal model)")
                txt = RESET_TMPL.format(name=name, cap=cap, variant=variant, pwl=pwl,
                                        clamp=clamp, tend=tend, maxstep="20u",
                                        out=f"../raw/{tag}.csv")
                p = os.path.join(HERE, f"reset_{tag}.cir")
                open(p, "w").write(txt)
                made.append(p)
    for cs_tag, cs in (("10p", "10p"), ("20p", "20p")):
        for rtag, rs in ADC_RS.items():
            for vin in ADC_TARGETS:
                if cs_tag == "20p" and (rtag != "1k" or vin not in (2.8, 1.52)):
                    continue
                tag = f"adc_Rs{rtag}_Cs{cs_tag}_Vin{vin}"
                txt = ADC_TMPL.format(rs=rs, vin=vin, cs=cs, out=f"../raw/{tag}.csv")
                p = os.path.join(HERE, f"{tag}.cir")
                open(p, "w").write(txt)
                made.append(p)
    print(f"generated {len(made)} netlists")


if __name__ == "__main__":
    main()
