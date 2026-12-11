# transfer.md — TRANSFER (disiapkan, belum final)

> **Status: BLOCKED sampai mentor memilih varian.** Laporan 04 mewajibkan prediksi transfer dibuat peserta **tanpa AI sebelum run**. Tabel di bawah adalah hasil oracle AI untuk ketiga kandidat. Fungsinya sebagai pembanding **setelah** peserta membuat prediksinya sendiri, bukan sebagai prediksi.

## 1. Hasil oracle (AI) untuk ketiga kandidat
| Varian | Oracle | SPICE | Catatan |
|---|---|---|---|
| Ramp 40 ms (C 10 µ) | RST naik melintasi 2,5 V di 22,3 ms (VDD 2,79 V); puncak 4,12 V; turun 90,0 ms. Supervisor: valid 32 ms, clock 40 ms, release 42 ms | `raw/T_ramp40ms_*.csv` | Di antara S1 dan S2: RC tidak mereset selama VDD < 2,79 V |
| Restart off 5 ms (C 10 µ) | V_C sebelum naik 4,11 V; puncak pulse kedua **0,90 V** (tidak ada reset). Supervisor release 216,9 ms | `raw/T_restart5ms_*.csv` | Off lebih pendek → C lebih penuh → pulse lebih kecil |
| Cs 20 pF | τ = 24 ns; residual @100 ns = 35,7 mV (11 LSB) FAIL; tacq min 174 ns | `raw/adc_Rs1k_Cs20p_*.csv` | Residual naik eksponensial terhadap Cs, bukan linear |

## 2. BIAS_READY (Bab 2) ↔ DATA_VALID
- **BIAS_READY** di Bab 2 menyatakan bahwa rangkaian bias/current mirror sudah keluar dari kondisi startup (bukan nol) dan arusnya sudah mendekati nominal.
- **DATA_VALID** di tugas ini menyatakan bahwa sampel ADC boleh dipercaya.
- Hubungannya: BIAS_READY adalah **prasyarat** tambahan yang setara dengan `supply_valid` dan `clock_ready`. Selama bias belum siap, komparator/buffer ADC belum punya arus kerja, sehingga sampel tidak boleh diberi DATA_VALID.
- **Kapan Vbias stabil tetapi cabang belum siap:** node Vbias (gate mirror) bisa sudah stabil, tetapi cabang keluaran yang diberi bias belum siap karena:
  1. kapasitor beban/decoupling cabang masih diisi oleh arus mirror yang terbatas (slew = I/C);
  2. transistor cabang belum saturasi (headroom VDS kurang saat VDD masih naik atau saat dip);
  3. cabang masih dalam kondisi startup (degenerate state nol) yang tidak terlihat dari Vbias saja.
- Implikasi: gate valid harus mengamati **besaran cabang** (arus atau tegangan keluaran cabang dalam jendela toleransi selama waktu tertentu), bukan hanya Vbias. Sama seperti reset tidak boleh dilepas hanya dari RC crossing (F1).

## 3. Yang harus diisi peserta (tanpa AI, sebelum run)
| Varian dipilih mentor | Prediksi peserta | Falsifier | Timestamp |
|---|---|---|---|
| ________ | ________ | ________ | ________ |
