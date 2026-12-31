# FG-09 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi menyusun kampanye dengan batas biaya, aturan BR-CAM-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-07.
- **E2E**: jalankan [UF-CAM-001](USER-FLOWS.md) sebagai pemasar; pastikan draf memuat sasaran tanpa mengirim pesan terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-CAM-001 | UT | US-CAM-001 | UF-CAM-001 | planned |
| IT-CAM-001 | IT | US-CAM-001 | UF-CAM-001 | planned |
| E2E-CAM-001 | E2E | US-CAM-001 | UF-CAM-001 | planned |
| K6-CAM-001 | K6 | US-CAM-001 | UF-CAM-001 | planned |
| UT-CAM-002 | UT | US-CAM-002 | UF-CAM-002 | planned |
| IT-CAM-002 | IT | US-CAM-002 | UF-CAM-002 | planned |
| E2E-CAM-002 | E2E | US-CAM-002 | UF-CAM-002 | planned |
| K6-CAM-002 | K6 | US-CAM-002 | UF-CAM-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
