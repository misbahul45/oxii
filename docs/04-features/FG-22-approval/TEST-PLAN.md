# FG-22 · Rencana pengujian

USER mengonfirmasi payload sendiri. Risiko tinggi memerlukan autentikasi ulang. Otorisasi independen eksternal tetap wajib.

- **Unit**: validasi konfirmasi USER, aturan BR-APR-001, konflik versi, kedaluwarsa, pembatalan, akun suspended, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi bisnis, penolakan USER lain dan ADMIN, transaksi atomik, serta dependensi FG-21 dan FG-34.
- **E2E**: jalankan [UF-APR-001](USER-FLOWS.md) sebagai USER. Pastikan keputusan terikat pada versi payload dan identitas USER terlihat setelah pembacaan ulang dan outcome diverifikasi.
- **Keamanan**: USER lain, ADMIN dengan hak platform, akun suspended, konfirmasi kedaluwarsa, payload berubah, dan tindakan canceled tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95. Angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Cakupan BDD wajib

| ID | Kasus |
|---|---|
| BDD-APR-001 | USER yang benar mengonfirmasi tindakan |
| BDD-APR-002 | USER lain tidak dapat mengonfirmasi tindakan |
| BDD-APR-003 | ADMIN tidak dapat mengonfirmasi melalui hak platform |
| BDD-APR-004 | konfirmasi kedaluwarsa ditolak |
| BDD-APR-008 | payload berubah memerlukan konfirmasi baru |
| BDD-APR-009 | tindakan canceled tidak dapat dieksekusi |
| BDD-APR-010 | eksekusi berulang tidak menggandakan efek |
| BDD-APR-011 | akun suspended tidak dapat mengeksekusi tindakan |

Cakupan tambahan yang dipertahankan: BDD-APR-005 untuk concurrency, BDD-APR-006 untuk permintaan revisi, dan BDD-APR-007 untuk penolakan revisi yang tidak berwenang atau kedaluwarsa.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-APR-001 | UT | US-APR-001 | UF-APR-001 | planned |
| IT-APR-001 | IT | US-APR-001 | UF-APR-001 | planned |
| E2E-APR-001 | E2E | US-APR-001 | UF-APR-001 | planned |
| K6-APR-001 | K6 | US-APR-001 | UF-APR-001 | planned |
| UT-APR-002 | UT | US-APR-002 | UF-APR-002 | planned |
| IT-APR-002 | IT | US-APR-002 | UF-APR-002 | planned |
| E2E-APR-002 | E2E | US-APR-002 | UF-APR-002 | planned |
| K6-APR-002 | K6 | US-APR-002 | UF-APR-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
