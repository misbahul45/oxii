# Verifikasi database

## Pemeriksaan lokal pada 29 Desember 2026

PostgreSQL Docker memiliki satu head Alembic `c236ed9b7a01`. Pengujian memakai database lokal `oxii`. Tidak ada downgrade terhadap skema aplikasi.

| Pemeriksaan | Hasil |
|---|---|
| `pytest -m integration tests/test_foundation.py` | 8/8 lulus. Siklus migrasi mencapai head, turun ke `8d0821d0ce43` lalu kembali ke head di skema sementara. Data tenant dasar tetap ada. |
| Metadata SQLAlchemy | 29 tabel model cocok dengan hasil migrasi untuk nama kolom, nullability dan PK. Tes juga memeriksa keberadaan FK, batas unik dan indeks model. |
| Inventaris PostgreSQL | 34 tabel publik terdiri atas 29 tabel model, empat tabel checkpoint LangGraph dan `alembic_version`. Nama dan aturan NULL 226 kolom cocok dengan [kamus data](DATA-DICTIONARY.md). |
| Perbandingan Alembic | Perbandingan seluruh skema terhadap ORM mengusulkan penghapusan empat tabel checkpoint dan tiga indeks yang dikelola LangGraph. Jangan menerapkan usulan tersebut. Tidak ada selisih lain yang terdeteksi. |
| RLS | 17 tabel dan 17 kebijakan `tenant_isolation`. Role sementara non-owner `NOBYPASSRLS` menolak akses lintas tenant termasuk penulisan ke `workspace_records`. |
| Konkurensi | Dua koneksi mencoba mencadangkan unit stok terakhir. Tes lulus. |

Role lokal `oxii` memiliki superuser dan BYPASSRLS. Bukti kebijakan tidak mencakup kredensial produksi. [Tinjauan fondasi](../15-handoff/FOUNDATION-REVIEW.md) mencatat penanggung jawab dan keputusan yang masih diperlukan.

[Daftar bagian](README.md)
