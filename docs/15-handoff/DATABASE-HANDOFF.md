# DATABASE-HANDOFF

Review [kamus data](../06-database/DATA-DICTIONARY.md), [cakupan](../06-database/TABLE-COVERAGE.md), [rancangan DESIGN_ONLY](../06-database/DESIGN-ONLY-RELATIONS.md), dan [isolasi tenant](../06-database/TENANCY-RLS.md).

Head lokal `2a91d8c60f4e`. Revision `c617a30bf821` sudah diterapkan; jangan ubah. RLS aktif pada 16 tabel operasional baru. Tabel runtime lama tidak berubah. Sebelum aplikasi membaca tabel itu, pastikan role runtime non-owner tanpa `BYPASSRLS` dan sesi menetapkan tenant GUC secara lokal dalam transaksi sesudah autentikasi.

Foundation test menggunakan schema disposable. Jangan downgrade database aplikasi. Lihat [bukti](VERIFICATION-REPORT.md) untuk hasil aktual.

[Daftar bagian](README.md)
