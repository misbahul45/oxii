# FG-38 · Rencana pengujian

USER membuka tiket sendiri. ADMIN membalas melalui akses terbatas.

- **Unit**: validasi membuka tiket dengan kode insiden, aturan BR-SUP-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-36.
- **E2E**: jalankan [UF-SUP-001](USER-FLOWS.md) sebagai anggota; pastikan tiket memiliki nomor pelacakan tanpa akses otomatis ke data terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-SUP-001 | UT | US-SUP-001 | UF-SUP-001 | planned |
| IT-SUP-001 | IT | US-SUP-001 | UF-SUP-001 | planned |
| E2E-SUP-001 | E2E | US-SUP-001 | UF-SUP-001 | planned |
| K6-SUP-001 | K6 | US-SUP-001 | UF-SUP-001 | planned |
| UT-SUP-002 | UT | US-SUP-002 | UF-SUP-002 | planned |
| IT-SUP-002 | IT | US-SUP-002 | UF-SUP-002 | planned |
| E2E-SUP-002 | E2E | US-SUP-002 | UF-SUP-002 | planned |
| K6-SUP-002 | K6 | US-SUP-002 | UF-SUP-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.

- UT-TKT-001, IT-TKT-001, E2E-TKT-001 · Hanya pembuka tiket dapat membaca balasan dan lampiran telah disaring
