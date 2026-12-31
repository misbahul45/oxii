# FG-39 · Rencana pengujian

ADMIN mengelola platform dengan audit. Isi bisnis memerlukan akses dukungan terbatas.

- **Unit**: validasi meninjau permintaan akses dukungan terbatas, aturan BR-ADM-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-38.
- **E2E**: jalankan [UF-ADM-001](USER-FLOWS.md) sebagai administrator; pastikan jejak audit memuat alasan dan masa berlaku akses terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-ADM-001 | UT | US-ADM-001 | UF-ADM-001 | planned |
| IT-ADM-001 | IT | US-ADM-001 | UF-ADM-001 | planned |
| E2E-ADM-001 | E2E | US-ADM-001 | UF-ADM-001 | planned |
| K6-ADM-001 | K6 | US-ADM-001 | UF-ADM-001 | planned |
| UT-ADM-002 | UT | US-ADM-002 | UF-ADM-002 | planned |
| IT-ADM-002 | IT | US-ADM-002 | UF-ADM-002 | planned |
| E2E-ADM-002 | E2E | US-ADM-002 | UF-ADM-002 | planned |
| K6-ADM-002 | K6 | US-ADM-002 | UF-ADM-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.

- UT-ACC-001, IT-ACC-001, E2E-ACC-001 · Suspensi mencabut sesi dan pemulihan tercatat tanpa akses isi bisnis

- UT-ADJ-001, IT-ADJ-001, E2E-ADJ-001 · Perubahan menyimpan alasan, nilai sebelum dan sesudah serta pelaku
