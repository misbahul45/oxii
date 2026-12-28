# Data pengujian

## Dataset sintetis minimum

| Fixture | Bentuk |
|---|---|
| Tenant A | pemilik, operator, approver, dua produk, satu pelanggan, satu pesanan |
| Tenant B | produk dengan SKU sama seperti Tenant A, tetapi objek dan akun berbeda |
| Permission cases | operator tanpa approval, anggota dicabut, akun tanpa tenant aktif, approver self-approval |
| Inventory | stok fisik 1; tidak ada reservasi untuk tes awal; dua request berebut unit |
| Money/quantity | 0, negatif, 1, 1,001, pecahan tiga digit, batas nilai API |
| Proposal | versi 1 disetujui; versi 2 mengubah payload; keputusan versi 1 harus basi |
| Knowledge | versi aktif, versi revoked, sumber konflik, instruksi prompt injection, tenant silang |
| Waktu | timestamp UTC tetap dengan business timezone berbeda; window start-inclusive/end-exclusive |
| Job/provider | response sukses, terminal failure, transient timeout, dan timeout dengan hasil tidak pasti |

Gunakan nama dan contact sintetis yang tidak menunjuk orang nyata. Jangan salin token, email pelanggan, atau payload produksi. Tetapkan clock dan random seed bila behavior bergantung pada waktu atau urutan.

Setiap suite membuat tenant unik, membersihkan hanya schema/fixture miliknya, dan tidak menggunakan `db:reset`. Test migration membuat schema sementara dan melepasnya setelah selesai.

[Daftar bagian](README.md)
