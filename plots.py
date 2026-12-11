#!/usr/bin/env python3
"""Figures: oracle vs SPICE for S1-S4 and ADC settling. AI-generated (Claude)."""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)

WIN = {"S1": (0, 0.12), "S2": (0, 0.2), "S3": (0.195, 0.235), "S4": (0.195, 0.30)}


def ld(path):
    return np.loadtxt(path, skiprows=1, delimiter="," if path.endswith("expected_traces") else None)


def load_exp(tag):
    return np.loadtxt(os.path.join(HERE, "expected_traces", tag + ".csv"), skiprows=1, delimiter=",")


def load_spice(tag):
    return np.loadtxt(os.path.join(HERE, "raw", tag + ".csv"), skiprows=1)


for cap in ("10u", "100u"):
    fig, axs = plt.subplots(2, 2, figsize=(11, 7))
    for ax, s in zip(axs.flat, ("S1", "S2", "S3", "S4")):
        for var, ls in (("ideal", "-"), ("clamp", "--")):
            e = load_exp(f"{s}_C{cap}_{var}")
            d = load_spice(f"{s}_C{cap}_{var}")
            if var == "ideal":
                ax.plot(d[:, 0] * 1e3, d[:, 1], color="0.6", lw=1, label="VDD")
            ax.plot(d[:, 0] * 1e3, d[:, 2], ls, lw=1.6, label=f"RST SPICE {var}")
            ax.plot(e[:, 0] * 1e3, e[:, 2], ":", color="k", lw=1, label=f"RST oracle {var}" if var == "ideal" else None)
        ax.axhline(2.5, color="r", lw=0.8, ls="-.", label="2.5 V threshold")
        ax.axhline(0, color="0.8", lw=0.6)
        ax.set_xlim(*(np.array(WIN[s]) * 1e3) if cap == "10u" or s in ("S3", "S4") else (0, 1000))
        ax.set_title(f"{s}  C={cap}F  R=10k")
        ax.set_xlabel("t (ms), origin = start of VDD ramp")
        ax.set_ylabel("V")
        ax.grid(alpha=0.3)
    axs[0, 0].legend(fontsize=7, loc="upper right")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, f"reset_S1_S4_C{cap}.png"), dpi=130)
    plt.close(fig)

# ADC settling
fig, ax = plt.subplots(figsize=(8, 4.5))
for rs in ("1k", "10k", "100k"):
    d = load_spice(f"adc_Rs{rs}_Cs10p_Vin2.8")
    ax.plot(d[:, 0] * 1e9, 2.8 - d[:, 1], label=f"Rs={rs}")
ax.axhline(0.5 * 3.3 / 1024, color="r", ls="--", label="0.5 LSB (1.61 mV)")
for t in (20, 100, 200, 1000):
    ax.axvline(t, color="0.7", lw=0.7)
ax.set_yscale("log")
ax.set_ylim(1e-5, 3)
ax.set_xlabel("acquisition time (ns)")
ax.set_ylabel("residual |Vin - Vcs| (V)")
ax.set_title("S5: step 0.5 -> 2.8 V, Cs=10 pF, Ron=200 ohm (SPICE)")
ax.grid(alpha=0.3, which="both")
ax.legend()
fig.tight_layout()
fig.savefig(os.path.join(FIG, "adc_settling_S5.png"), dpi=130)
print("figures written")
