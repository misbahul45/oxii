# FG-04 · Rencana pengujian

- **Unit**: validasi memilih ruang kerja berdasarkan slug, aturan BR-WSP-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-02.
- **E2E**: jalankan [UF-WSP-001](USER-FLOWS.md) sebagai pemilik; pastikan hanya data ruang kerja terpilih yang tampil terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-WSP-001 | UT | US-WSP-001 | UF-WSP-001 | planned |
| IT-WSP-001 | IT | US-WSP-001 | UF-WSP-001 | planned |
| E2E-WSP-001 | E2E | US-WSP-001 | UF-WSP-001 | planned |
| K6-WSP-001 | K6 | US-WSP-001 | UF-WSP-001 | planned |
| UT-WSP-002 | UT | US-WSP-002 | UF-WSP-002 | planned |
| IT-WSP-002 | IT | US-WSP-002 | UF-WSP-002 | planned |
| E2E-WSP-002 | E2E | US-WSP-002 | UF-WSP-002 | planned |
| K6-WSP-002 | K6 | US-WSP-002 | UF-WSP-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
