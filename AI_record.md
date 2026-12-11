# AI_record.md

## 1. Interaksi bermakna
| # | Prompt (ringkas) | Klaim AI | Independent check | Keputusan |
|---|---|---|---|---|
| 1 | "Kerjakan B–F" | Oracle RC: v(t+h) = v·e^{-h/τ} + kτ(1−e^{-h/τ}) per segmen VDD linear | Dibandingkan dengan ngspice (solver berbeda): 114/114 baris ideal PASS (±10 mV, ±25 µs) | ACCEPT |
| 2 | (AI internal) | Versi pertama `readiness_events` menganggap segmen naik 3→5 V juga bisa membuat supply invalid | Program error "unsupported profile" pada S3 | **CORRECT**: transisi dibuat bergantung arah segmen (naik hanya bisa ON di 4,0 V; turun hanya OFF di 3,8 V) |
| 3 | (AI internal) | DUT supervisor berbasis sampel cukup akurat | Verifikasi: T_ramp40ms clock-ready meleset 30 µs > toleransi 25 µs | **CORRECT**: DUT diperbaiki dengan interpolasi crossing VDD (bukan melonggarkan toleransi). Toleransi tidak diubah |
| 4 | (AI internal) | Property check "early release" menghitung jumlah sampel | Langkah waktu SPICE tidak seragam, dan t = 0 selalu dianggap pelanggaran (VDD = 0) | **CORRECT**: diganti durasi (s) dan hanya dihitung saat VDD ≥ 1,0 V (asumsi: di bawah itu logika tidak jalan) |
| 5 | (AI) | Clamp ideal −0,7 V cukup untuk oracle | SPICE dioda: −0,87 V pada S4 C 100 µ; 20 baris clamp FAIL | **REJECT sebagai bukti presisi**: dicatat sebagai model boundary di failure_records.md |
| 6 | (AI) | "Kapasitor besar memperbaiki semua masalah reset RC" — klaim umum yang diuji | S3 C 100 µ: RC melepas reset di 201,08 ms saat VDD = 3,41 V (brownout) | **REJECT** klaim umum (counterexample) |

## 2. Yang wajib dicek ulang oleh peserta sebelum defense
1. Hitung ulang dengan tangan: S1 puncak, S2 crossing, S4 pulse kedua, Rs maksimum, kode 2,8 V.
2. Pahami kenapa RST negatif saat dip (lihat manual §4).
3. Jalankan `./run.sh` di mesin sendiri (Ubuntu + ngspice) dan bandingkan `manifest.sha256` / hasil.
