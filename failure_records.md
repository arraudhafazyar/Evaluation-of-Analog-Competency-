# failure_records.md — BREAK / DIAGNOSE / REPAIR

> Label: dibuat oleh AI (Claude). Angka berasal dari `logs/verification_summary.md` (run.sh). Lihat `AI_record.md`.
> Format per mutant: before / failure / first divergence / cause / repair / after.

## F1 — Reset release hanya dari RC crossing
| Item | Isi |
|---|---|
| Before | Nominal: reset release dari causal supervisor; early release = 0 s di semua profil |
| Mutant | `dut_logic.py F1`: `reset = (RST > 2,5 V)`; supply/clock diabaikan |
| Stimulus yang memunculkan invalid | **S2** (slow ramp) dan **S3** (dip) |
| Failure (signature) | Reset tidak aktif padahal R01 belum terpenuhi: **49,3 ms** di S2 (C 10 µ), **16,4 ms** di S3 (C 10 µ); terdeteksi di 24/24 run |
| First divergence | S2: t = 20,0 ms, VDD = 1,00 V, RST = 0,91 V < 2,5 V. Node RST tertinggal dari VDD karena C ikut terisi selama ramp (v → kτ, bukan VDD) |
| Cause | RC hanya tahu waktu, tidak tahu level supply maupun clock. Ambang tetap 2,5 V juga tidak bermakna saat VDD < 2,5 V. Pada dip/restart, C masih bermuatan sehingga RST justru negatif |
| Repair | Release dari causal supervisor (R01.1–R01.5); RC hanya diamati |
| After | Early release **0 s** di semua profil (regression S1–S5 + transfer) |

## F2 — Acquisition terlalu pendek / Rs terlalu besar
| Item | Isi |
|---|---|
| Before | Nominal Rs 1 k, tacq 100 ns: residual 0,17 LSB, PASS |
| Mutant | `dut_logic.py F2`: flag settle diambil dari asumsi desain nominal (selalu PASS), padahal Rs = 10 kΩ atau tacq = 20 ns |
| Stimulus | S5: step 0,5→1,52 V, Rs 10 k, tacq 100 ns |
| Failure | 56 sampel "valid" tapi belum settle; 12 keputusan salah. Contoh: Vin 1,52 V → V_Cs 1,137 V → **LOW**, truth HIGH. Vin 2,8 V → V_rec 1,94 V → HIGH (**kebetulan benar**, akurasi salah) |
| First divergence | Tegangan **Cs di akhir tacq** (muatan belum pindah), sebelum quantizer |
| Cause | τ = (10k + 200)·10 pF = 102 ns ≈ tacq; perlu 7,26 τ = 741 ns |
| Repair (kontrak) | **Rs dipertahankan 10 kΩ**; tacq dinaikkan ke **1 µs** (kontrak: tacq ≥ 7,26·(Rs+Ron)·Cs = 741 ns, margin 35 %). Alternatif: buffer/driver impedansi rendah sebelum MUX (tidak dimodelkan) |
| After | Vin 1,52 V: residual 0,017 LSB, decision HIGH, PASS |
| Trade-off | Throughput turun ±10× pada kanal itu. Dengan tacq tetap 100 ns, desain **FAIL** untuk Rs 10 k; tidak feasible tanpa mengubah timing atau drive |

## F3 — Reference-valid gate di-bypass, Vref aktual 3,2 V
| Item | Isi |
|---|---|
| Before | Nominal: semua sampel Vref 3,2 V → INVALID |
| Mutant | `dut_logic.py F3`: `ref_ok = True` |
| Stimulus | S5: Vin 1,47 V, Rs 1 k, tacq 100 ns, Vref 3,2 V |
| Failure | 28 sampel valid dengan Vref invalid, 4 keputusan salah. Vin 1,47 → code 470 → V_rec 1,516 → **HIGH**, truth LOW. Vin 1,45 → LOW (**kebetulan benar**, error +44 mV) |
| First divergence | V_Cs benar (settle PASS); error pertama di **skala quantizer** (code) karena firmware menganggap 3,3 V |
| Cause | Gain error 3,3/3,2 = +3,1 % (≈ +46 mV di 1,5 V ≈ 14 LSB) |
| Repair | Pulihkan gate `|Vref − 3,3| ≤ 5 mV` |
| After | 0 sampel valid yang melanggar kontrak; 0 keputusan salah |

## Mutant checker (verifikasi independen)
| Item | Isi |
|---|---|
| Mutant | Checker membaca tacq dalam µs, bukan ns (`broken_checker_settle` di `verify.py`) |
| Hasil | Checker rusak menyatakan **56/56** pelanggaran F2 "settled" → F2 lolos tanpa terdeteksi |
| Pelajaran | Checker juga bisa salah; karena itu oracle dibuat terpisah dan checker diuji dengan mutant |

## Deviasi oracle vs SPICE yang tercatat (bukan mutant)
| Item | Isi |
|---|---|
| Kasus | Varian clamp, S3/S4/restart: 20 baris FAIL terhadap toleransi ±150 mV |
| Besar | RST min SPICE −0,87 V vs oracle −0,70 V; puncak setelah recovery +0,2 V |
| Penyebab | Oracle memakai clamp ideal −0,7 V. Dioda nyata: Vd ≈ n·VT·ln(I/IS) + I·RS naik saat arus besar (≈ 0,5 A pada S4) dan turun saat arus kecil (hold) |
| Status | **Model boundary**, dijelaskan; varian ideal 114/114 PASS. Perbaikan berikut: oracle clamp dengan persamaan dioda |
