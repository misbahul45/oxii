# ADR-002: PostgreSQL sebagai sumber data operasional

**Status:** PROPOSED

## Konteks

Order, stok, finance, approval, dan audit memerlukan transaksi durable, constraints, relasi tenant, dan reconciliation. Redis lebih sesuai untuk cache/coordination dengan masa hidup terbatas.

## Keputusan yang diusulkan

Simpan state operasional durable di PostgreSQL. Gunakan Redis untuk cache dan coordination yang dapat dibangun ulang. Mulai retrieval knowledge dengan PostgreSQL full-text/relational; tambahkan vector extension atau layanan khusus hanya setelah benchmark dan evaluasi menunjukkan kebutuhan.

## Konsekuensi

Foreign key, unique constraint, transaksi, dan migrasi adalah bagian dari kebenaran domain. Kehilangan Redis tidak boleh menghapus ledger, approval, atau sumber kebenaran job. Status queue/job durable harus tetap di PostgreSQL atau layanan terkelola dengan delivery state yang terverifikasi.

[Batas transaksi](../02-domain/TRANSACTION-BOUNDARIES.md)
