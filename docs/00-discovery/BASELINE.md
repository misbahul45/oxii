# Baseline repo dan tahap

## Yang ada di repo

Repo ini adalah monorepo TypeScript dan Python. `apps/web` memakai Next.js App Router. `apps/api` memakai FastAPI, SQLAlchemy, Alembic, LangGraph, PostgreSQL, Redis, dan QStash. `packages/api-client` menyimpan klien API yang dihasilkan dari OpenAPI.

## Tahap produk

Fase saat ini adalah spesifikasi dan fondasi basis data. Spesifikasi produk belum menjadi otorisasi implementasi fitur. Migrasi fondasi lokal telah diterapkan; gunakan [laporan verifikasi](../15-handoff/VERIFICATION-REPORT.md) untuk status pemeriksaan terakhir dan bedakan hasil lama dari hasil pada HEAD saat ini.

## Bukti dan batasnya

| Klaim | Bukti | Batas |
|---|---|---|
| Stack lokal menjalankan API, web, PostgreSQL, Redis dan jalur QStash validasi | layanan Docker yang aktif dan laporan handoff | status layanan tidak membuktikan perilaku setiap fitur |
| Migrasi fondasi tersedia | Alembic revision `c617a30bf821` pada laporan handoff | migrasi tidak membuktikan kontrak domain sudah diimplementasikan |
| Jalur publik smoke pernah lulus | laporan handoff | hasil itu tidak menggantikan pemeriksaan ulang setelah perubahan |
| E2E tamu dan login pernah lulus 2/2 | hasil Docker yang dilaporkan pada sesi ini | hanya mencakup dua skenario, bukan seluruh perjalanan inti |

## Baseline yang harus dicatat untuk setiap pemeriksaan

Catat commit, tanggal UTC, lingkungan, perintah persis, jumlah kasus, hasil aktual, dan lokasi artefak. Jangan menyalin hasil dari laporan terdahulu sebagai hasil HEAD terbaru.

[Daftar bagian](README.md)
