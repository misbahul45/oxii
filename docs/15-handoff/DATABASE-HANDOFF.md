# DATABASE-HANDOFF

Review [kamus data](../06-database/DATA-DICTIONARY.md), [cakupan](../06-database/TABLE-COVERAGE.md), [rancangan DESIGN_ONLY](../06-database/DESIGN-ONLY-RELATIONS.md), dan [isolasi tenant](../06-database/TENANCY-RLS.md).

Head lokal `c236ed9b7a01` mencakup 17 tabel dengan RLS. Revisi yang sudah diterapkan tetap immutable. Operasi workspace menetapkan tenant secara lokal dalam transaksi. Sebelum produksi, buktikan role runtime non-owner tanpa superuser atau `BYPASSRLS` pada semua jalur terkait. Lihat [hasil database](../06-database/DATABASE-VERIFICATION.md).

Foundation test menggunakan schema disposable. Jangan downgrade database aplikasi. Lihat [bukti](VERIFICATION-REPORT.md) untuk hasil aktual.

[Daftar bagian](README.md)
