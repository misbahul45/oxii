# FG-14 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi mencadangkan satu unit stok terakhir, aturan BR-INV-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-13.
- **E2E**: jalankan [UF-INV-001](USER-FLOWS.md) sebagai petugas gudang; pastikan stok tersedia nol dan stok fisik tetap satu terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-INV-001 | UT | US-INV-001 | UF-INV-001 | planned |
| IT-INV-001 | IT | US-INV-001 | UF-INV-001 | planned |
| E2E-INV-001 | E2E | US-INV-001 | UF-INV-001 | planned |
| K6-INV-001 | K6 | US-INV-001 | UF-INV-001 | planned |
| UT-INV-002 | UT | US-INV-002 | UF-INV-002 | planned |
| IT-INV-002 | IT | US-INV-002 | UF-INV-002 | planned |
| E2E-INV-002 | E2E | US-INV-002 | UF-INV-002 | planned |
| K6-INV-002 | K6 | US-INV-002 | UF-INV-002 | planned |
| UT-INV-003 | UT | US-INV-003 | UF-INV-003 | planned |
| IT-INV-003 | IT | US-INV-003 | UF-INV-003 | planned |
| E2E-INV-003 | E2E | US-INV-003 | UF-INV-003 | planned |
| K6-INV-003 | K6 | US-INV-003 | UF-INV-003 | planned |
| UT-INV-004 | UT | US-INV-004 | UF-INV-004 | planned |
| IT-INV-004 | IT | US-INV-004 | UF-INV-004 | planned |
| E2E-INV-004 | E2E | US-INV-004 | UF-INV-004 | planned |
| K6-INV-004 | K6 | US-INV-004 | UF-INV-004 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
