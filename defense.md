---
title: "AEIDC-FZ-01 — Catatan persiapan defense"
subtitle: "Label: disusun oleh AI (Claude) sebagai bahan belajar peserta. Defense sendiri wajib tanpa AI."
---

# Cara memakai catatan ini
Jangan dihafal. Untuk tiap pertanyaan, pegang **mekanismenya** (kalimat tebal), lalu latih menghitung dengan angka lain. Mentor akan memberi angka baru.

# 1. Gambar arus saat ramp dan dip
- **Ramp naik:** VDD naik → C dipaksa menambah muatan → arus mengalir **VDD → C → RST → R → GND**. Tegangan di R (= RST) positif.
- **Dip / off:** VDD turun cepat, sedangkan V_C tidak bisa berubah cepat → C "mendorong" node RST ke bawah. Arus **berbalik: GND → R → RST → C → VDD**. Karena arus di R mengalir dari GND ke RST, RST < 0.
- Rumus: $i = C\,d(V_{DD}-V_{RST})/dt = V_{RST}/R$.

# 2. Kenapa RST bisa negatif
- **Tegangan kapasitor tidak bisa loncat; tegangan node bisa.** $V_{RST} = V_{DD} - V_C$. Kalau VDD turun 2 V dalam 0,1 ms dan V_C tetap ≈ 4,33 V, maka RST ≈ 3 − 4,33 = −1,33 V.
- Di chip nyata, dioda ESD akan menjepit (clamp) dan mengalirkan arus injeksi. Karena itu model ini tidak boleh langsung disambung ke pin fisik.

# 3. Prediksi pulse kedua pada off-time baru
$$v_{peak} \approx \underbrace{k\tau(1-e^{-T_r/\tau})}_{\text{dorongan ramp}} - \underbrace{V_{C,0}\,e^{-t_{off}/\tau}}_{\text{sisa muatan}}\,e^{-T_r/\tau}$$
- Contoh S4 (τ 0,1 s, off 20 ms, naik 1 ms): 4,975 − 4,325·e^{-0,2}·e^{-0,01} = **1,47 V**.
- Off 5 ms: 4,975 − 4,325·e^{-0,05}·0,99 = **0,90 V**. Off lebih pendek → sisa muatan lebih besar → pulse lebih kecil.
- Supaya pulse > 2,5 V perlu $V_{C,0}e^{-t_{off}/\tau} < 2{,}5$ → off ≥ τ·ln(4,325/2,5) ≈ **55 ms** (untuk C 10 µF).

# 4. Bedakan supply valid dan clock ready
- **supply_valid** adalah pernyataan tentang **tegangan sekarang** (VDD ≥ 4,0 V; lepas di < 3,8 V; hysteresis mencegah kedip).
- **clock_ready** adalah pernyataan tentang **riwayat**: supply sudah valid **terus-menerus** selama 8 ms. Bisa saja supply valid tapi clock belum siap (0–8 ms setelah valid).
- Reset baru lepas 2 ms setelah clock_ready. Contoh S1: 0,8 → 8,8 → 10,8 ms.

# 5. Prediksi residual ADC ketika Cs berubah
- $\text{residual} = \Delta V\,e^{-t_{acq}/((R_s+R_{on})C_s)}$.
- **Cs naik 2× → τ naik 2× → eksponennya separuh**, sehingga residual naik secara eksponensial, bukan 2×. Cs 10 → 20 pF: 0,55 mV → 35,7 mV (65×).
- tacq minimum = 7,26·τ → 87 ns menjadi 174 ns.

# 6. Decision benar tetapi accuracy salah
- Decision hanya membandingkan dengan 1,5 V. Error besar tidak terlihat bila jauh dari ambang.
- Contoh: Rs 10 kΩ, Vin 2,8 V → terbaca 1,94 V → HIGH (benar), tapi error 860 mV. Vref 3,2 V, Vin 1,45 V → LOW (benar), tapi error +44 mV.
- Karena itu **code dan reconstructed error diverifikasi terpisah dari decision**, dan sampel invalid diberi label INVALID, bukan LOW.

# 7. First divergence dan alasan independent oracle
- **First divergence** adalah besaran fisik pertama yang menyimpang. Settling attack → muatan Cs di akhir tacq. Vref attack → skala quantizer (code). F1 → node RST tertinggal dari VDD sejak awal ramp.
- **Independent oracle:** kalau "kunci jawaban" diambil dari SPICE/DUT, kesalahan DUT ikut jadi kunci, sehingga tidak pernah terdeteksi. Oracle di sini dihitung dari persamaan dan dijalankan **sebelum** SPICE. Checker pun diuji: checker yang salah satuan (µs vs ns) meloloskan 56/56 sampel F2 yang salah.

# Angka cepat untuk diingat
| Besaran | Nilai |
|---|---|
| τ (10k·10µ / 10k·100µ) | 0,1 s / 1 s |
| 1τ → sisa 37 %, 3τ → 5 %, 5τ → < 1 % | |
| LSB (3,3 V, 10 bit) / 0,5 LSB | 3,22 mV / 1,61 mV |
| ln(2,3 V / 0,5 LSB) | 7,26 |
| Rs maks untuk 100 ns | 1,18 kΩ |
