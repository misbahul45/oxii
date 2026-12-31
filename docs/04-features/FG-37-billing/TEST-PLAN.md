# FG-37 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi memeriksa konsumsi kuota bulanan, aturan BR-BIL-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-04.
- **E2E**: jalankan [UF-BIL-001](USER-FLOWS.md) sebagai pemilik; pastikan sisa kuota memakai hak paket periode aktif terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-BIL-001 | UT | US-BIL-001 | UF-BIL-001 | planned |
| IT-BIL-001 | IT | US-BIL-001 | UF-BIL-001 | planned |
| E2E-BIL-001 | E2E | US-BIL-001 | UF-BIL-001 | planned |
| K6-BIL-001 | K6 | US-BIL-001 | UF-BIL-001 | planned |
| UT-BIL-002 | UT | US-BIL-002 | UF-BIL-002 | planned |
| IT-BIL-002 | IT | US-BIL-002 | UF-BIL-002 | planned |
| E2E-BIL-002 | E2E | US-BIL-002 | UF-BIL-002 | planned |
| K6-BIL-002 | K6 | US-BIL-002 | UF-BIL-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.

- UT-PLN-001, IT-PLN-001, E2E-PLN-001 · Versi harga lama tetap dapat diaudit dan paket tidak mengubah peran

- UT-SUB-001, IT-SUB-001, E2E-SUB-001 · Periode aktif tidak bertumpuk dan perubahan paket berlaku pada waktu efektif

- UT-PAY-001, IT-PAY-001, E2E-PAY-001 · Callback sah ganda atau terlambat tidak menggandakan pembayaran

- UT-MTR-001, IT-MTR-001, E2E-MTR-001 · Permintaan serentak tidak melampaui batas dan retry dihitung sekali
