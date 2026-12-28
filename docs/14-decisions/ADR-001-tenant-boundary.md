# ADR-001: Tenant sebagai batas data dan policy

**Status:** PROPOSED

## Konteks

OXII mendukung beberapa usaha dan pengguna dalam satu aplikasi. Semua data bisnis, AI context, cache, job, dan support access harus menghormati kepemilikan yang sama.

## Keputusan yang diusulkan

Gunakan tenant sebagai batas kepemilikan, query scope, policy, dan audit. Workspace memilih tenant context; membership menentukan actor yang dapat menggunakannya.

## Alternatif

- Workspace entity kedua dengan relasi tenant/workspace membutuhkan aturan konsistensi dan pemilik data tambahan.
- Database per tenant meningkatkan isolasi tetapi memperbesar provisioning, migration, dan query operational costs.

## Konsekuensi

Repository, cache, event, vector/search, job, dan composite foreign key harus membawa tenant scope. Jika tenant context hilang, operasi gagal tertutup. Laporan lintas tenant memerlukan jalur yang diberi otorisasi terpisah.

[Isolasi tenant](../12-security/TENANT-ISOLATION.md)
