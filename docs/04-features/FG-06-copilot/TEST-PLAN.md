# FG-06 · Rencana pengujian

- **Unit**: validasi menanyakan kebijakan retur, aturan BR-COP-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-26.
- **E2E**: jalankan [UF-COP-001](USER-FLOWS.md) sebagai pemilik; pastikan jawaban mencantumkan kutipan dokumen aktif terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-COP-001 | UT | US-COP-001 | UF-COP-001 | planned |
| IT-COP-001 | IT | US-COP-001 | UF-COP-001 | planned |
| E2E-COP-001 | E2E | US-COP-001 | UF-COP-001 | planned |
| K6-COP-001 | K6 | US-COP-001 | UF-COP-001 | planned |
| UT-COP-002 | UT | US-COP-002 | UF-COP-002 | planned |
| IT-COP-002 | IT | US-COP-002 | UF-COP-002 | planned |
| E2E-COP-002 | E2E | US-COP-002 | UF-COP-002 | planned |
| K6-COP-002 | K6 | US-COP-002 | UF-COP-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
