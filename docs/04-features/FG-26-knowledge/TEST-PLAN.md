# FG-26 · Rencana pengujian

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
| E2E-KNO-001 | E2E | US-KNO-001 | UF-KNO-001 | planned |
| K6-KNO-001 | K6 | US-KNO-001 | UF-KNO-001 | smoke lokal |
| UT-KNO-002 | UT | US-KNO-002 | UF-KNO-002 | planned |
| IT-KNO-002 | IT | US-KNO-002 | UF-KNO-002 | planned |
| E2E-KNO-002 | E2E | US-KNO-002 | UF-KNO-002 | planned |
| K6-KNO-002 | K6 | US-KNO-002 | UF-KNO-002 | planned |

Pada Docker pengembangan, `tests/unit/test_knowledge_ingest.py` lulus 15 kasus. `tests/integration/test_workspace_http.py` lulus, termasuk sesi, role, tenant, penerbitan, pencarian versi aktif, riwayat berpaginasi, unggahan, kutipan Copilot dari berkas terunggah, retry, dan batas ukuran. Suite API `tests/unit tests/integration` lulus sebelum penambahan pemeriksaan kutipan terakhir; uji HTTP terdampak lulus setelahnya. Alembic lokal berada pada `d17e59a1f4b8`; indeks pencarian revisi ada di PostgreSQL. `bun run generate:api -- --verify`, Ruff, dan mypy lulus. `tests/k6/knowledge.js` lulus 3 iterasi dengan satu pengguna virtual, 12/12 pemeriksaan, dan 0/13 permintaan gagal. p95 teramati 229,24 ms untuk unggah terbit dan 156,23 ms untuk pencarian; sampel ini terlalu kecil untuk menetapkan SLA. E2E UI TASK-KNO-001 belum dijalankan. Ambang performa ditetapkan setelah uji beban representatif.

Baris TASK-KNO-002 masih rancangan uji. Status resmi cerita dan kontrak produksi tetap mengikuti tinjauan PM.
