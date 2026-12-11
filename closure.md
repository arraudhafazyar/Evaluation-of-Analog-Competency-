# closure.md — status kekurangan laporan 01–03 (draf)

| Kekurangan (laporan 04 §A) | Baseline | Perubahan | New evidence | Reviewer | Status |
|---|---|---|---|---|---|
| R1: WBS hlm. 37 vs 90 tidak konsisten | WBS asli (tidak ditimpa) | Satu set angka; dicek 3 cara (tangan/oracle/SPICE) | manual.pdf, expected.csv, comparison.csv | ____ | PARTIALLY CLOSED (menunggu review + defense) |
| R1: PWL reset tidak membuktikan supervisor | WBS asli | Reset dari RC fisik + causal supervisor terpisah; tidak ada PWL pada RST | spice/reset_*.cir, dut_logic.py | ____ | PARTIALLY CLOSED |
| R1: clock absent | WBS asli | clock_ready 8 ms + hold 2 ms | logs/nominal/dut_results_nominal.csv | ____ | PARTIALLY CLOSED |
| R1: model RC dari KCL untuk ramp/dip/restart, dua crossing, clamp | Exam A2(b) | Diturunkan; dua crossing S2; clamp berlabel asumsi | manual.pdf §1–5, figures/ | ____ | PARTIALLY CLOSED |
| R2: raw source/CSV belum ada; decision ≠ sample accuracy | WBS GPIO/AFE | Hanya bagian data-valid/oracle tercakup di sini | raw/, verify.py | ____ | OPEN (WBS GPIO/filter belum dikerjakan di paket ini) |
| R3: Exam Phase A | submission awal | — | — | ____ | BLOCKED (perlu varian mentor, 45 menit tanpa AI) |
| R4: Exam Phase B | phaseb/ di repo | — | — | ____ | OPEN |
| R5: matriks kontribusi Bab 0–4 | repo AFE-Qualification | — | — | ____ | OPEN |
| Prediction ownership (S1–S5) | — | — | prediction_original.pdf (belum ada) | ____ | BLOCKED |
