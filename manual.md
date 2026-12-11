---
title: "AEIDC-FZ-01 — Perhitungan manual (CALCULATE)"
subtitle: "Label: dihitung oleh AI (Claude) atas permintaan peserta — bukan hitungan tangan asli peserta. Lihat AI_record.md."
---

# 1. Reset RC: penurunan KCL

Rangkaian: C dari VDD ke RST, R dari RST ke ground. Pin RST dianggap tidak menarik arus (model ideal).

Arus lewat C sama dengan arus lewat R (KCL di node RST):

$$C\,\frac{d(V_{DD}-v)}{dt} = \frac{v}{R} \quad\Longrightarrow\quad \frac{dv}{dt} = \frac{dV_{DD}}{dt} - \frac{v}{\tau},\qquad \tau = RC$$

Dengan $V_C = V_{DD} - v$ (tegangan **kapasitor**) dan $v = V_{RST}$ (tegangan **node** terhadap ground). Keduanya berbeda: $V_C$ tidak bisa loncat seketika, sedangkan $v$ bisa loncat kalau VDD loncat.

**Step ideal** VDD: 0 → V0 di t = 0: $V_C(0^+) = 0$ sehingga $v(0^+) = V_0$, lalu $v(t) = V_0 e^{-t/\tau}$.

**Ramp** dengan slope k (V/s), mulai dari $v_0$:
$$v(t) = v_0 e^{-t/\tau} + k\tau\,(1-e^{-t/\tau})$$
Selama ramp, RST mendekati $k\tau$, bukan VDD. Tanda negatif untuk k (VDD turun) membuat RST bisa **negatif**.

| C | τ |
|---|---|
| 10 µF | 0,1 s |
| 100 µF | 1 s |

# 2. S1 — fast ramp 0→5 V dalam 1 ms (k = 5000 V/s)

- Akhir ramp: $v = 5000\cdot0{,}1\,(1-e^{-0{,}01}) = 4{,}975$ V (puncak).
- Crossing naik 2,5 V: $1-e^{-t/\tau} = 0{,}005$ → t = 0,501 ms (VDD = 2,51 V).
- Crossing turun: $t = 1\text{ ms} + 0{,}1\ln(4{,}975/2{,}5) = 69{,}82$ ms.
- **Step ideal** (pembanding): puncak 5 V di t = 0, crossing turun $\tau\ln 2 = 69{,}31$ ms. Selisih ramp vs step: puncak −25 mV, crossing +0,51 ms (≈ setengah durasi ramp).
- **C = 100 µF:** puncak 4,9975 V; crossing turun 693,6 ms.
- **Supervisor (R01):** VDD ≥ 4,0 V di 0,8 ms → clock-ready 8,8 ms → reset release **10,8 ms**.
- RC-only release (69,8 ms) **lebih lambat** dari supervisor; aman untuk S1, tapi tidak tahu apa pun tentang supply/clock.

# 3. S2 — slow ramp 0→5 V dalam 100 ms (k = 50 V/s)

- Selama ramp: $v = 50\cdot0{,}1\,(1-e^{-t/0{,}1}) = 5(1-e^{-t/0{,}1})$; VDD = 50t.
- **First physical divergence:** sejak t = 0, $v < V_{DD}$ karena kapasitor ikut terisi selama ramp. Akibatnya RST < 2,5 V selama VDD 1…3,47 V: tidak ada reset saat logika setengah hidup.
- Crossing naik: $1-e^{-t/\tau} = 0{,}5$ → **t = 69,31 ms, VDD = 3,47 V**.
- Puncak di akhir ramp: **3,161 V** (100 ms). Crossing turun: $0{,}1 + 0{,}1\ln(3{,}161/2{,}5) =$ **123,4 ms**.
- **C = 100 µF:** crossing naik 51,3 ms (VDD 2,56 V), puncak 4,758 V, turun 743,6 ms.
- **Supervisor:** valid 80 ms → clock 88 ms → release **90 ms**.

# 4. S3 — dip 5→3 V (0,1 ms), tahan 6 ms, naik 0,1 ms; event t = 201 ms

Kondisi awal (C = 10 µF): $v(201\text{ ms}) = 4{,}975\,e^{-0{,}2/0{,}1} = 0{,}673$ V → $V_C = 4{,}327$ V.

- Turun 2 V dalam 0,1 ms (k = −20000 V/s): $v = 0{,}673e^{-0{,}001} - 2000(1-e^{-0{,}001}) =$ **−1,326 V** (RST minimum).
- Pada saat itu $V_C = 3 - (-1{,}326) = 4{,}326$ V: **tegangan kapasitor hampir tidak berubah, tetapi tegangan node turun di bawah 0**. Inilah beda node voltage vs capacitor voltage.
- Tahan 6 ms: $v = -1{,}326\,e^{-0{,}06} = -1{,}249$ V; $V_C$ = 4,249 V.
- Naik 2 V: $v \approx -1{,}249 + 2{,}0 =$ **0,751 V** < 2,5 V → **RC-only tidak menghasilkan reset**.
- **Supervisor:** VDD < 3,8 V di 201,06 ms → reset aktif, clock-ready 0. VDD ≥ 4,0 V di 207,15 ms → clock 215,15 ms → release **217,15 ms**.
- **C = 100 µF:** RST di event masih 4,092 V (RC reset masih aktif dari power-up). Dip menurunkan RST ke 2,09 V → RST **melintasi 2,5 V turun di 201,08 ms saat VDD = 3,41 V**: RC-only justru melepas reset di tengah brownout, lalu aktif lagi di 207,12 ms. Kapasitor besar bukan solusi.
- **Clamp (−0,7 V):** RST dibatasi −0,7 V; arus dioda ikut mengosongkan C sehingga $V_C$ sebelum recovery 3,66 V (oracle) dan puncak setelah recovery 1,34 V. Masih < 2,5 V.

# 5. S4 — quick restart: 5→0 V (0,1 ms), off 20 ms, naik 1 ms

- Turun 5 V dalam 0,1 ms (k = −50000): $v = 0{,}672 - 4{,}998 =$ **−4,325 V** (ideal).
- **Charge awal** sebelum naik lagi: VDD = 0 sehingga $V_C = -v$; $V_C = 4{,}325\,e^{-0{,}02/0{,}1} =$ **3,541 V**.
- Pulse kedua (naik 5 V dalam 1 ms): $v_{peak} = -3{,}541\,e^{-0{,}01} + 4{,}975 =$ **1,469 V** < 2,5 V → **tidak ada reset pulse**. Rumus umum untuk off-time baru:
$$v_{peak} \approx k\tau(1-e^{-T_r/\tau}) - V_{C,0}\,e^{-t_{off}/\tau}\,e^{-T_r/\tau}$$
- **C = 100 µF:** $V_C$ di event hanya 0,908 V (karena RST masih tinggi); setelah off 20 ms: 0,891 V; puncak 4,108 V → reset pulse ada, crossing turun 718,7 ms.
- **Clamp:** RST ditahan −0,7 V sehingga C cepat kosong ($V_C$ ≈ 0,57 V oracle / 0,37 V SPICE) → puncak 4,41 V (oracle) / 4,61 V (SPICE) → reset pulse ada. Clamp membantu restart, tapi arus injeksi besar (≈ C·dV/dt = 0,5 A) — tidak boleh ke pin chip tanpa evaluasi.
- **Supervisor:** invalid 201,02 ms → valid 221,9 ms → clock 229,9 ms → release **231,9 ms**.

# 6. S5 — ADC

**LSB** = 3,3/1024 = 3,2227 mV; 0,5 LSB = 1,6113 mV. Step ΔV = 2,3 V.

$$\text{residual} = \Delta V\,e^{-t_{acq}/\tau},\qquad \tau = (R_s + R_{on})C_s,\qquad t_{acq,min} = \tau\ln\frac{\Delta V}{0{,}5\,\text{LSB}} = 7{,}264\,\tau$$

| Rs | τ | residual @100 ns | @200 ns | tacq min |
|---|---|---|---|---|
| 1 kΩ | 12 ns | 0,55 mV (0,17 LSB) PASS | ≈0 PASS | 87 ns |
| 10 kΩ | 102 ns | 0,863 V (268 LSB) FAIL | 0,324 V FAIL | 741 ns |
| 100 kΩ | 1,002 µs | 2,08 V FAIL | 1,88 V FAIL | 7,28 µs |

- **Batas Rs** untuk tacq = 100 ns: $R_s + R_{on} \le 100\text{ ns}/(7{,}264\cdot10\text{ pF}) = 1377$ Ω → **Rs ≤ 1,18 kΩ**. Nominal 1 kΩ hanya punya margin ~18 %.
- **Kode 2,8 V @ Vref 3,3:** floor(2,79945/3,3·1024) = 868 → V_rec = 868,5·3,3/1024 = 2,79888 V (error −1,1 mV, < 0,5 LSB).
- **Vref aktual 3,2 V** (firmware tetap anggap 3,3): code 895 → V_rec 2,8859 V (**+85,9 mV**). Sampel ditandai **INVALID** karena ref_valid gagal (|3,2−3,3| = 100 mV > 5 mV).
- **Keputusan bisa kebetulan sama:**
  - Vref 3,2, Vin 1,45 V: V_rec 1,4937 → LOW (sama dengan truth) walau error +44 mV.
  - Vref 3,2, Vin 1,47 V: V_rec 1,5163 → HIGH, truth LOW → **salah**.
  - Rs 10 k, 100 ns, Vin 2,8: V_rec 1,94 → HIGH (kebetulan benar), Vin 1,52: V_rec 1,136 → LOW (**salah**).
- **First physical error:** serangan settling → error pertama di **muatan Cs pada akhir tacq** (sebelum quantizer). Serangan Vref → V_Cs benar, error pertama di **skala quantizer** (code).
- **Ambiguity di 1,5 V:** budget 5,50 mV → Vin 1,498 / 1,500 / 1,505 V dinyatakan AMBIGUOUS; 1,52 dan 1,47 V tidak.

# 7. Transfer (disiapkan; mentor memilih satu)

| Varian | Hasil oracle |
|---|---|
| Ramp 40 ms (C 10 µ) | RST naik melintasi 2,5 V di 22,3 ms (VDD 2,79 V), puncak 4,12 V, turun 90,0 ms; supervisor release 42 ms |
| Restart off 5 ms (C 10 µ) | $V_C$ sebelum naik 4,11 V → puncak pulse kedua 0,90 V (tidak ada reset); supervisor release 216,9 ms |
| Cs 20 pF | τ = 24 ns, residual 100 ns = 35,7 mV (11 LSB) FAIL; tacq min 174 ns |
