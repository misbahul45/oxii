# DATABASE-VERIFICATION

## Hasil fondasi database

| Pemeriksaan | Hasil | Bukti |
|---|---|---|
| `bun run db:migrate` dalam service API | Lulus | Alembic meng-upgrade `c617a30bf821 → 2a91d8c60f4e` |
| Tes fondasi DB di container | Lulus, 8 kasus | `uv run --locked pytest -m integration tests/test_foundation.py` |
| RLS schema lokal | Lulus | Query PostgreSQL menghasilkan head `2a91d8c60f4e`, 16 policy `tenant_isolation`, 16 tabel `relrowsecurity=true` |
| Ruff untuk berkas migrasi dan tes DB | Lulus | `uv run --locked ruff check migrations/env.py tests/test_foundation.py` |
| Integration suite | Lulus, 12 kasus | Run Docker terakhir; 8 di antaranya adalah tes foundation |
| Metadata dan indeks lokal | Lulus terbatas | `compare_metadata` menghasilkan 0 selisih; `public` memiliki 75 index termasuk PK, 47 di luar PK |

Tes migrasi memakai schema disposable. RLS diuji dengan role sementara non-owner tanpa `BYPASSRLS`; role koneksi `oxii` adalah superuser sehingga hasil tersebut tidak membuktikan profil runtime. Tidak ada tabel runtime lama yang diberi RLS.

Pemeriksaan penuh lint/typecheck/unit/integration/smoke dari sesi terpadu dicatat pada laporan rekayasa utama. Tes produksi, deploy dan perubahan konfigurasi role produksi tidak dijalankan.

[Daftar bagian](README.md)
