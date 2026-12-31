# FG-10 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi mengonfirmasi dua unit produk dalam pesanan, aturan BR-SAL-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-12, FG-14.
- **E2E**: jalankan [UF-SAL-001](USER-FLOWS.md) sebagai kasir; pastikan pesanan menyimpan harga saat konfirmasi dan reservasi dua unit terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-SAL-001 | UT | US-SAL-001 | UF-SAL-001 | planned |
| IT-SAL-001 | IT | US-SAL-001 | UF-SAL-001 | planned |
| E2E-SAL-001 | E2E | US-SAL-001 | UF-SAL-001 | planned |
| K6-SAL-001 | K6 | US-SAL-001 | UF-SAL-001 | planned |
| UT-SAL-002 | UT | US-SAL-002 | UF-SAL-002 | planned |
| IT-SAL-002 | IT | US-SAL-002 | UF-SAL-002 | planned |
| E2E-SAL-002 | E2E | US-SAL-002 | UF-SAL-002 | planned |
| K6-SAL-002 | K6 | US-SAL-002 | UF-SAL-002 | planned |
| UT-SAL-003 | UT | US-SAL-003 | UF-SAL-003 | planned |
| IT-SAL-003 | IT | US-SAL-003 | UF-SAL-003 | planned |
| E2E-SAL-003 | E2E | US-SAL-003 | UF-SAL-003 | planned |
| K6-SAL-003 | K6 | US-SAL-003 | UF-SAL-003 | planned |
| UT-SAL-004 | UT | US-SAL-004 | UF-SAL-004 | planned |
| IT-SAL-004 | IT | US-SAL-004 | UF-SAL-004 | planned |
| E2E-SAL-004 | E2E | US-SAL-004 | UF-SAL-004 | planned |
| K6-SAL-004 | K6 | US-SAL-004 | UF-SAL-004 | planned |
| UT-SAL-005 | UT | US-SAL-005 | UF-SAL-005 | planned |
| IT-SAL-005 | IT | US-SAL-005 | UF-SAL-005 | planned |
| E2E-SAL-005 | E2E | US-SAL-005 | UF-SAL-005 | planned |
| K6-SAL-005 | K6 | US-SAL-005 | UF-SAL-005 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
