# requirements.md — AEIDC-FZ-01 (Power, reset and sample-validity challenge)

> **Status label.** Dokumen ini dibuat oleh AI (Claude) atas permintaan peserta, setelah peserta menyatakan dosen mengizinkan bantuan AI. Lihat `AI_record.md`. Ini **bukan** prediksi asli peserta.
> Scope: low-voltage **teaching model**, bukan kualifikasi silikon, bukan model pin/chip fisik. Tidak memakai mains atau tegangan tinggi.

## 0. Definisi umum
- **Time origin:** t = 0 s adalah saat VDD mulai naik dari 0 V.
- **S3/S4 event time:** rail nominal tercapai di t = 1 ms. Event dip/restart dimulai **200 ms kemudian, di t = 201 ms** (MODEL-ASSUMED: interpretasi "setelah 200 ms pada rail nominal").
- **Crossing** diukur dengan interpolasi linear di antara dua sampel yang mengapit level.

## 1. R01 — Supply dan clock (kontrak supervisor)
| ID | Kontrak | Nilai |
|---|---|---|
| R01.1 | `supply_valid` naik saat VDD ≥ 4,0 V | hysteresis teaching |
| R01.2 | `supply_valid` turun saat VDD < 3,8 V | bukan rating hardware |
| R01.3 | `clock_ready` = 1 setelah `supply_valid` kontinu 8 ms; = 0 seketika saat supply invalid | tidak mengklaim oscillator fisik |
| R01.4 | `reset` (active-HIGH) aktif sampai `clock_ready`, lalu ditahan **2 ms** lagi | release = t_valid + 10 ms |
| R01.5 | Setiap supply invalid mengaktifkan reset dan memulai ulang readiness | |

## 2. R02 — Baseline RC
- C dari VDD ke RST, R = 10 kΩ dari RST ke ground. C ∈ {10 µF, 100 µF} → τ ∈ {0,1 s; 1 s}.
- Ambang pengamatan tetap 2,5 V (teaching). RST > 2,5 V dibaca "reset aktif".
- **Batas validitas ambang:** ambang tetap 2,5 V hanya bermakna bila VDD sudah cukup tinggi. Saat VDD < ~2,5 V, RST tidak mungkin > 2,5 V (RST ≤ VDD), jadi "reset tidak aktif" di awal ramp adalah artefak ambang, bukan bukti MCU aman. Ambang pin nyata biasanya relatif terhadap VDD dan bergeser terhadap PVT.
- Model awal ideal: RST **boleh negatif**. Varian clamp: dioda dari ground ke RST (MODEL-ASSUMED). Oracle memakai clamp ideal −0,7 V; SPICE memakai dioda (IS = 1e-12, N = 1, RS = 0,1 Ω).
- **Larangan:** jangan sambungkan model ini ke chip fisik tanpa evaluasi batas pin (absolute max, arus injeksi dioda ESD).

## 3. R03 — ADC boundary
| Parameter | Nilai |
|---|---|
| Sumber | step 0,5 → 2,8 V (Cs pre-charged 0,5 V) |
| Rsource | 1 kΩ nominal; uji 10 k / 100 k |
| Ron (switch) | 200 Ω (asumsi teaching) |
| Cs | 10 pF |
| tacq | 100 ns nominal; uji 200 ns, 20 ns, 1 µs |
| ADC | 10 bit, Vref actual nominal 3,3 V, firmware mengasumsikan 3,3 V |
| LSB (Vref 3,3 V) | 3,2227 mV; 0,5 LSB = 1,6113 mV |

- **Settling PASS:** |Vin − V_Cs(tacq)| ≤ 0,5 LSB pada **Vref aktual**.
- **Quantizer:** code = floor(V_Cs / Vref_actual × 1024), saturasi 0…1023.
- **Reconstruction midpoint:** V_rec = (code + 0,5) × 3,3 / 1024. Batas endpoint: code 0 mewakili [0, 1 LSB), titik tengahnya 0,5 LSB (bukan 0 V); code 1023 mewakili [1023 LSB, ∞) karena saturasi, jadi input ≥ Vref tidak bisa direkonstruksi.
- **Reference-valid:** |Vref_actual − 3,3| ≤ 5 mV. Ini syarat tambahan, **bukan** bukti akurasi total 0,5 LSB: error Vref 5 mV saja memberi gain error 5/3,3 × Vin ≈ 2,3 mV (0,7 LSB) di 1,5 V.

## 4. R04 — DATA_VALID dan decision
```
DATA_VALID = supply_valid AND clock_ready AND NOT reset AND ref_valid AND settle_pass(akhir tacq)
decision   = HIGH/LOW dari V_rec vs 1,5 V   jika DATA_VALID
           = INVALID                         jika tidak (BUKAN LOW)
```
- **Oracle truth** berasal dari nilai input target (Vin), tidak pernah dari data DUT.
- **Ambiguity band:** |Vin − 1,5 V| ≤ budget, dengan budget = 0,5 LSB (kuantisasi) + 0,5 LSB (settling) + Vin × 5 mV/3,3 V (toleransi Vref) ≈ **5,50 mV di 1,5 V**. Di dalam band, keputusan HIGH/LOW tidak dinilai benar/salah, hanya dicatat AMBIGUOUS.

## 5. Stimulus
| ID | Stimulus | Varian |
|---|---|---|
| S1 | VDD 0→5 V dalam 1 ms, tahan | C 10 µ/100 µ, ideal/clamp |
| S2 | VDD 0→5 V dalam 100 ms | idem |
| S3 | t = 201 ms: 5→3 V dalam 0,1 ms, tahan 6 ms, naik 0,1 ms | idem |
| S4 | t = 201 ms: 5→0 V dalam 0,1 ms, tahan 20 ms, naik 1 ms | idem |
| S5 | step 0,5→Vin, Vin ∈ {2,8; 1,52; 1,505; 1,50; 1,498; 1,47; 1,45} V; Rs ∈ {1, 10, 100} kΩ; tacq ∈ {20, 100, 200, 1000} ns; Vref ∈ {3,3; 3,2} V | |
| Transfer (disiapkan) | ramp 40 ms; restart off 5 ms; Cs 20 pF | mentor memilih satu |

## 6. Toleransi perbandingan (ditetapkan sebelum perbandingan, di `verify.py`)
| Besaran | Toleransi | Alasan |
|---|---|---|
| Tegangan RC (ideal) | ±10 mV | solver ngspice reltol 1e-6; oracle eksak per segmen |
| Waktu crossing RC (ideal) | ±max(25 µs; 0,2 %) | maxstep SPICE 20 µs + interpolasi |
| Event readiness | ±25 µs | crossing VDD diinterpolasi |
| Varian clamp | ±150 mV; ±3 % | **model boundary:** clamp ideal vs dioda eksponensial |
| ADC V_Cs | ±0,1 mV (≈0,03 LSB) | |
| code, decision, flag | eksak | |

## 7. Acceptance (dari laporan 04 §E)
1. Tidak ada reset release sebelum R01 terpenuhi; setiap supply invalid mengaktifkan reset dan membatalkan DATA_VALID.
2. Setiap sampel yang ditandai valid memenuhi kontrak residual dan Vref (dinilai oleh oracle, bukan flag DUT).
3. Sampel invalid tidak menghasilkan keputusan valid.
4. Code dan reconstructed error diverifikasi terpisah.
5. F1/F2/F3 menghasilkan signature yang terdeteksi; regression setelah repair lulus.
6. Mutant checker (salah satuan ns) menunjukkan mismatch.
