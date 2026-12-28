# DECISION-LOG

| Keputusan | Catatan |
|---|---|
| Tenant | `tenants` menjadi batas usaha. Tidak ada tabel workspace kedua. |
| Relasi | FK gabungan tenant/id mencegah relasi antar tenant. |
| Ledger | `financial_transactions` menjadi catatan transaksi foundation tunggal. |
| Eksekusi | `jobs` dan checkpoint yang ada dipakai ulang. `workflow_runs` adalah duplikat. |
| RLS | Hanya 16 tabel baru yang dilindungi; runtime lama tidak berubah. Tenant GUC harus lokal dalam transaksi. |
| Migrasi | `c617a30bf821` tidak diubah setelah terpasang. Alembic CLI memilih `DATABASE_DIRECT_URL` jika ada; caller programmatic tetap berwenang atas URL/connection. |
| UI/API | Fitur UI dan API bisnis tetap belum dimulai. Drift `/ready` butuh task API tersendiri. |

Rationale dan alternatif lengkap dicatat pada ADR terkait dan [dokumen database](../06-database/README.md). Tambahkan ADR sebelum memperluas keputusan arsitektur.

[Daftar bagian](README.md)
