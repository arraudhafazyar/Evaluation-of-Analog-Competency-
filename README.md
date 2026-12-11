# AEIDC-FZ-01 — Power, reset and sample-validity challenge

Peserta: Arraudha Fazya Ramadhani · AEAS v1.0 · Laporan 04 Rev01

## Cara menjalankan
```bash
./run.sh        # Ubuntu + ngspice + python3 (numpy, matplotlib)
```
Urutan: oracle → SPICE → event logic → verifikasi → figur → manifest. Oracle menulis `expected.csv` **sebelum** SPICE dijalankan.

## Isi paket (laporan 04 §E)
| Wajib | File | Status |
|---|---|---|
| requirements.md | `requirements.md` | ada |
| physical_diagram.pdf | `physical_diagram.pdf` | ada (AI) |
| prediction_original.pdf | `prediction_original_README.md` | **BLOCKED**, peserta harus menulis tangan |
| manual.pdf | `manual.pdf` (sumber `manual.md`) | ada (AI) |
| oracle.py, expected.csv | `oracle.py`, `expected.csv`, `expected_traces/` | ada |
| spice/*.cir | `spice/` (47 netlist + generator) | ada |
| run.sh / command README | `run.sh`, README ini | ada |
| tools_versions.txt | `tools_versions.txt` | ada |
| manifest.sha256 | `manifest.sha256` | ada |
| raw/*.csv | `raw/` (output ngspice) | ada |
| logs/nominal, logs/fault, logs/repair | `logs/` | ada |
| comparison.csv | `comparison.csv` | ada |
| failure_records.md | `failure_records.md` | ada |
| AI_record.md | `AI_record.md` | ada |
| transfer.md | `transfer.md` | disiapkan; menunggu pilihan mentor |
| defense.pdf | `defense.pdf` (catatan belajar) | ada (AI) |
| closure | `closure.md` | draf |

## Hasil utama (`logs/verification_summary.md`)
- Oracle vs SPICE, model ideal: **114/114 PASS**; readiness 30/30; ADC 1681/1681.
- Varian clamp: 20 baris di luar toleransi → model boundary (clamp ideal vs dioda), dijelaskan di `failure_records.md`.
- Acceptance: tidak ada early reset release; tidak ada sampel valid yang melanggar kontrak; Vref 3,2 V → INVALID.
- Mutant F1/F2/F3 terdeteksi; repair dan regression lulus; mutant checker (µs vs ns) menunjukkan mismatch.
- **RC-only FAIL** (diizinkan laporan 04, dijelaskan): S2 tidak mereset saat VDD < 3,47 V; S3/S4 C 10 µF tidak ada reset pulse; S3 C 100 µF melepas reset di tengah brownout.

## Batas model
Teaching model 5 V. Bukan model pin, oscillator, atau silikon. Jangan disambungkan ke chip fisik tanpa evaluasi batas pin.
