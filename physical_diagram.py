#!/usr/bin/env python3
"""physical_diagram.pdf — teaching-model diagram (AI-generated, Claude)."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.backends.backend_pdf import PdfPages

HERE = os.path.dirname(os.path.abspath(__file__))


def box(ax, x, y, w, h, txt, fc="#EEEDFE", ec="#534AB7", fs=8):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02", fc=fc, ec=ec, lw=0.8))
    ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=fs)


def arrow(ax, x0, y0, x1, y1, c="k", ls="-", lw=1.0):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=10,
                                 color=c, ls=ls, lw=lw))


def wire(ax, xs, ys, c="k", lw=1.0, ls="-"):
    ax.plot(xs, ys, color=c, lw=lw, ls=ls)


with PdfPages(os.path.join(HERE, "physical_diagram.pdf")) as pdf:
    fig, ax = plt.subplots(figsize=(11.7, 8.3))
    ax.set_xlim(0, 120); ax.set_ylim(0, 85); ax.axis("off")
    ax.text(60, 82, "AEIDC-FZ-01 — physical teaching model (bukan skematik silikon)",
            ha="center", fontsize=12, weight="bold")
    ax.text(60, 78.5, "Label: digambar oleh AI (Claude) atas permintaan peserta; bukan gambar SEE/DRAW asli peserta",
            ha="center", fontsize=8, color="#A32D2D")

    # --- Power + RC reset ---
    ax.text(14, 72, "POWER + RESET RC", fontsize=9, weight="bold")
    box(ax, 4, 60, 12, 7, "VDD source\nPWL 0-5 V", fc="#E6F1FB", ec="#185FA5")
    wire(ax, [10, 10], [60, 54])
    wire(ax, [7, 13], [54, 54], lw=2.5); wire(ax, [7, 13], [52.5, 52.5], lw=2.5)
    ax.text(14, 53.2, "C = 10 µF / 100 µF\n(node penyimpan muatan:\nV_C = VDD − RST)", fontsize=7, va="center")
    wire(ax, [10, 10], [52.5, 46])
    ax.plot(10, 46, "o", color="k", ms=4)
    ax.text(3, 46, "RST", fontsize=9, weight="bold", va="center")
    wire(ax, [10, 10], [46, 42])
    zz = [42, 41, 40, 39, 38, 37, 36]
    wire(ax, [10, 11.5, 8.5, 11.5, 8.5, 11.5, 10], zz)
    ax.text(12.5, 39, "R = 10 kΩ", fontsize=7, va="center")
    wire(ax, [10, 10], [36, 32]); wire(ax, [7.5, 12.5], [32, 32]); wire(ax, [8.5, 11.5], [31, 31])
    ax.text(10, 29.3, "GND", fontsize=7, ha="center")
    # clamp diode (dashed)
    wire(ax, [10, 18, 18], [46, 46, 43], ls="--", c="#854F0B")
    ax.plot([16.8, 19.2, 18, 16.8], [40, 40, 42, 40], color="#854F0B", lw=0.8, ls="--")
    wire(ax, [16.8, 19.2], [42.3, 42.3], c="#854F0B", ls="--")
    wire(ax, [18, 18, 10], [40, 34, 34], ls="--", c="#854F0B")
    ax.text(20, 41, "clamp (MODEL-\nASSUMED, varian)", fontsize=6.5, color="#854F0B", va="center")
    # currents
    arrow(ax, 2.5, 58, 2.5, 35, c="#D85A30", lw=1.4)
    ax.text(0.5, 47, "i saat\nRAMP\nnaik", fontsize=6.5, color="#D85A30", ha="left")
    arrow(ax, 6, 35, 6, 58, c="#378ADD", lw=1.4, ls="--")
    ax.text(14, 31.5, "i saat DIP / OFF\n(berbalik: GND→R→RST\n→C→VDD; RST < 0)", fontsize=6.5, color="#378ADD")

    # --- Supervisor ---
    ax.text(38, 72, "CAUSAL SUPERVISOR (event logic)", fontsize=9, weight="bold")
    box(ax, 32, 62, 22, 6, "supply_valid\nON ≥ 4.0 V | OFF < 3.8 V", fc="#E1F5EE", ec="#0F6E56")
    box(ax, 32, 53, 22, 6, "clock_ready\nvalid kontinu 8 ms", fc="#E1F5EE", ec="#0F6E56")
    box(ax, 32, 44, 22, 6, "reset (active-HIGH)\nrelease = clock + 2 ms", fc="#E1F5EE", ec="#0F6E56")
    arrow(ax, 16, 63.5, 32, 65)
    ax.text(20, 65.5, "VDD sense", fontsize=6.5)
    arrow(ax, 43, 62, 43, 59); arrow(ax, 43, 53, 43, 50)
    ax.text(33, 40.5, "supply invalid → reset ON, clock 0,\nreadiness mulai ulang", fontsize=6.5)
    ax.text(33, 36, "RC RST hanya DIAMATI (2.5 V),\nbukan sumber release (F1 = mutant)", fontsize=6.5, color="#A32D2D")

    # --- ADC path ---
    ax.text(74, 72, "ADC SAMPLING PATH", fontsize=9, weight="bold")
    box(ax, 62, 60, 10, 7, "Vs\n0.5→2.8 V", fc="#FAECE7", ec="#993C1D")
    box(ax, 75, 61.5, 8, 4, "Rs 1k", fc="#F1EFE8", ec="#5F5E5A")
    box(ax, 86, 61.5, 9, 4, "Ron 200Ω\n(switch)", fc="#F1EFE8", ec="#5F5E5A", fs=7)
    wire(ax, [72, 75], [63.5, 63.5]); wire(ax, [83, 86], [63.5, 63.5]); wire(ax, [95, 100], [63.5, 63.5])
    ax.plot(100, 63.5, "o", color="k", ms=4)
    wire(ax, [100, 100], [63.5, 58]); wire(ax, [97, 103], [58, 58], lw=2.5); wire(ax, [97, 103], [56.5, 56.5], lw=2.5)
    wire(ax, [100, 100], [56.5, 53]); wire(ax, [98, 102], [53, 53])
    ax.text(104, 57.3, "Cs 10 pF\n(node penyimpan\nmuatan sampel)", fontsize=7, va="center")
    arrow(ax, 76, 68, 98, 68, c="#D85A30", lw=1.2)
    ax.text(80, 69, "i = (Vs − V_Cs)/(Rs+Ron), turun eksponensial", fontsize=6.5, color="#D85A30")
    box(ax, 92, 42, 16, 7, "Quantizer\nfloor(V/Vref·1024)\nsat 0..1023", fc="#EEEDFE", ec="#534AB7", fs=7)
    arrow(ax, 100, 53, 100, 49)
    box(ax, 72, 42, 14, 7, "Vref actual\n3.3 V (uji 3.2 V)", fc="#FAEEDA", ec="#854F0B", fs=7)
    arrow(ax, 86, 45.5, 92, 45.5)
    box(ax, 92, 31, 16, 7, "code → V_rec\n(code+0.5)·3.3/1024", fc="#EEEDFE", ec="#534AB7", fs=7)
    arrow(ax, 100, 42, 100, 38)

    # --- Valid gate ---
    box(ax, 60, 14, 34, 10, "DATA_VALID = supply_valid AND clock_ready AND NOT reset\nAND ref_valid (|Vref−3.3| ≤ 5 mV) AND settle_pass (≤ 0.5 LSB)",
        fc="#EAF3DE", ec="#3B6D11", fs=7.5)
    box(ax, 98, 15, 18, 8, "decision\nV_rec ≥ 1.5 V → HIGH\nelse LOW\ninvalid → INVALID (≠ LOW)", fc="#EAF3DE", ec="#3B6D11", fs=6.5)
    arrow(ax, 43, 44, 63, 24); arrow(ax, 79, 42, 77, 24); arrow(ax, 104, 31, 106, 23); arrow(ax, 94, 19, 98, 19)
    arrow(ax, 100, 53, 88, 24, ls=":")
    ax.text(80, 30, "settle check\n(akhir tacq)", fontsize=6.5)

    # --- KNOWN / OPEN / MODEL-ASSUMED ---
    ax.text(2, 22, "KNOWN (dari soal)", fontsize=8, weight="bold", color="#0F6E56")
    ax.text(2, 21, "R=10k, C=10/100µ, 4.0/3.8 V, 8 ms, 2 ms,\nRs, Cs=10p, Ron=200, 10 bit, Vref 3.3, 0.5 LSB,\nthreshold 1.5 V, stimulus S1–S5", fontsize=6.5, va="top")
    ax.text(2, 13, "OPEN", fontsize=8, weight="bold", color="#A32D2D")
    ax.text(2, 12, "ambang RST pin nyata (PVT), oscillator fisik,\nbatas arus injeksi pin, Rs toleransi,\nwaktu S3/S4 relatif ke apa", fontsize=6.5, va="top")
    ax.text(30, 13, "MODEL-ASSUMED", fontsize=8, weight="bold", color="#854F0B")
    ax.text(30, 12, "pin RST tanpa arus, clamp −0.7 V ideal,\nsumber ADC ideal, switch = 200 Ω linear,\nevent t = 201 ms, t=0 = mulai ramp", fontsize=6.5, va="top")
    pdf.savefig(fig)
    plt.close(fig)
print("physical_diagram.pdf written")
