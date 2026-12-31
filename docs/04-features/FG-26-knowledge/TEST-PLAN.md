# FG-26 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi menerbitkan revisi panduan retur, aturan BR-KNO-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-04.
- **E2E**: jalankan [UF-KNO-001](USER-FLOWS.md) sebagai editor; pastikan pencarian mengutip versi yang diterbitkan terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Pemeriksaan lokal TASK-KNO-001 di bawah belum merupakan penerimaan kontrak produksi.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-KNO-001 | UT | US-KNO-001 | UF-KNO-001 | bukti lokal parsial |
| IT-KNO-001 | IT | US-KNO-001 | UF-KNO-001 | lulus lokal |
| E2E-KNO-001 | E2E | US-KNO-001 | UF-KNO-001 | lulus lokal |
| K6-KNO-001 | K6 | US-KNO-001 | UF-KNO-001 | smoke lokal |
| UT-KNO-002 | UT | US-KNO-002 | UF-KNO-002 | planned |
| IT-KNO-002 | IT | US-KNO-002 | UF-KNO-002 | planned |
| E2E-KNO-002 | E2E | US-KNO-002 | UF-KNO-002 | planned |
| K6-KNO-002 | K6 | US-KNO-002 | UF-KNO-002 | planned |

Pada 30 Desember 2026, tiga skenario Playwright di `apps/web/acceptance/knowledge.spec.ts` lulus di Docker. Editor masuk dari dashboard, menerbitkan revisi teks, membuka sumber dan memeriksa riwayat v1 serta v2. Uji unggahan memeriksa pratinjau lokal, satu POST setelah konfirmasi dan isi sumber setelah pencarian. Akun admin tidak melihat formulir dan tidak mengirim permintaan pustaka.

Lima uji integrasi di `test_workspace_http.py` dan `test_evidence_flow.py` lulus. Jumlah kueri daftar sama untuk dua dan enam dokumen. Pencarian memperlakukan % dan _ pada subjek sebagai karakter literal. Uji integritas menolak digest yang berubah. Pemeriksaan kontrak OpenAPI dan klien hasil generator lulus.

Pada `tests/k6/knowledge.js`, satu pengguna virtual menjalankan tiga iterasi. Seluruh 12 pemeriksaan lulus dan tidak ada kegagalan dari 13 permintaan. p95 publikasi 247,29 ms dan p95 pencarian 97,63 ms. Tiga iterasi belum cukup untuk menetapkan SLA. Verifikasi Figma dan kontrak produksi masih menunggu tinjauan.

Baris TASK-KNO-002 masih rancangan uji. Status resmi cerita dan kontrak produksi tetap mengikuti tinjauan PM.
