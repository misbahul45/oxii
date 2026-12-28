# Hasil verifikasi

Semua test dan quality gate yang disebut di bawah berjalan di stack Docker development. Hasil lokal tidak menyatakan kesiapan produksi.

| Pemeriksaan | Status | Bukti |
|---|---|---|
| Migrasi database | Lulus | `bun run db:migrate` via service API menerapkan `c617a30bf821 → 2a91d8c60f4e`; pemeriksaan ulang lulus di stack yang dibangun ulang. |
| Database foundation | Lulus | `pytest -m integration tests/test_foundation.py`: 8 passed. Termasuk migration cycle, metadata PK/unique/FK/index, constraints, RLS dan kompetisi dua koneksi. |
| RLS aktual | Lulus terbatas | PostgreSQL lokal: head `2a91d8c60f4e`, 16 policy `tenant_isolation`, 16 relation dengan RLS aktif. Tes policy memakai role disposable `NOBYPASSRLS`. Role `oxii` sendiri superuser. |
| Ruff database files | Lulus | Lint dan format lima berkas database lulus di container. |
| E2E | Lulus | 2/2 setelah production build, memakai URL default tanpa override dan tanpa restart. |
| `doctor` dan `infra:up` | Lulus | Berjalan pada stack Docker development yang dibangun ulang. |
| Cakupan API | Lulus | `test:coverage` lulus dengan cakupan 50%. |
| `bun run check:ci` | Lulus | Keluar dengan kode 0 pada Docker menggunakan `TURBO_FORCE=true`. Format 81 berkas API dan 62 berkas web sesuai Prettier, lint 0 error dan 2 peringatan navigasi Next, typecheck, build, 47 tes web, 5 tes API, 6 tes contracts, 1 tes adapter client, 12 tes integration, smoke, dan verifikasi OpenAPI lulus. |
| EXPLAIN lokal | Lulus terbatas | Query read-only dengan UUID sintetis memilih indeks SKU, order-customer, stock-balance, dan payment-order. Data tidak representatif dan tidak memberi klaim performa. |

Percobaan E2E awal gagal setelah login dan menghasilkan URL artefak dengan kredensial demo. Nilai dan URL itu tidak dicatat di dokumen ini. Kegagalan awal bersifat historis. Setelah production build pada stack yang dibangun ulang, E2E lulus 2/2 dengan URL default dan tanpa restart.

Semua hasil runtime di atas berasal dari stack development lokal. E2E menggunakan `http://localhost:3000`; tidak ada kredensial produksi atau secret yang digunakan. Hasil ini belum menjadi persetujuan Project Manager.

Tidak ada tes database produksi, deploy, restore backup, benchmark representatif, atau pemeriksaan role runtime produksi. Lihat [risiko tersisa](REMAINING-RISKS.md) dan [status saat ini](../11-engineering-loop/CURRENT-STATE.md).

[Daftar bagian](README.md)
