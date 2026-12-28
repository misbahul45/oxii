# Hasil verifikasi

Semua test dan quality gate yang disebut di bawah berjalan di stack Docker development. Hasil lokal tidak menyatakan kesiapan produksi.

| Pemeriksaan | Status | Bukti |
|---|---|---|
| Migrasi database | Lulus | `bun run db:migrate` via service API menerapkan `c617a30bf821 → 2a91d8c60f4e`. |
| Database foundation | Lulus | `pytest -m integration tests/test_foundation.py`: 8 passed. Termasuk migration cycle, metadata PK/unique/FK/index, constraints, RLS dan kompetisi dua koneksi. |
| RLS aktual | Lulus terbatas | PostgreSQL lokal: head `2a91d8c60f4e`, 16 policy `tenant_isolation`, 16 relation dengan RLS aktif. Tes policy memakai role disposable `NOBYPASSRLS`. Role `oxii` sendiri superuser. |
| Ruff database files | Lulus | Lint dan format lima berkas database lulus di container. |
| Docker lint, typecheck dan build | Lulus | Dijalankan oleh orkestrator di Docker; Project Manager belum meninjau atau menyetujui hasil. |
| Unit web dan API | Lulus | Dijalankan oleh orkestrator di Docker: 47 tes web dan 5 tes API unit. |
| Integration | Lulus | Dijalankan oleh orkestrator di Docker: 12 tes, termasuk 8 tes database foundation. |
| Smoke | Lulus | Dijalankan oleh orkestrator di Docker; alur login, job dan event lulus. |
| E2E | Lulus | 2/2 dua kali berurutan setelah restart web, dengan `E2E_BASE_URL=http://localhost:3000` di container `e2e`. |
| `bun run check` | Gagal | Drift OpenAPI `GET /ready` pada `operationId`, `summary`, dan `description`, dari metadata lama ke `ready_check`. Perlu peninjauan pada HEAD/API owner. |
| Doctor dan infra:up dari API container | Gagal | Docker CLI tidak tersedia di container API. Host Compose berhasil membangun/menjalankan service. |
| EXPLAIN lokal | Lulus terbatas | Query read-only dengan UUID sintetis memilih indeks SKU, order-customer, stock-balance, dan payment-order. Data tidak representatif dan tidak memberi klaim performa. |

Percobaan E2E awal gagal setelah login dan menghasilkan URL artefak dengan kredensial demo. Nilai dan URL itu tidak dicatat di dokumen ini. Setelah web di-restart, E2E lulus dua kali memakai alamat localhost yang diteruskan ke container. Jangan gunakan artefak awal.

Semua hasil runtime di atas berasal dari stack development lokal. E2E menggunakan `http://localhost:3000`; tidak ada kredensial produksi atau secret yang digunakan. Hasil ini belum menjadi persetujuan Project Manager.

Tidak ada tes database produksi, deploy, restore backup, benchmark representatif, atau pemeriksaan role runtime produksi. Lihat [risiko tersisa](REMAINING-RISKS.md) dan [status saat ini](../11-engineering-loop/CURRENT-STATE.md).

[Daftar bagian](README.md)
