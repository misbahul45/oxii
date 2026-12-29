# DATABASE-ARCHITECTURE

PostgreSQL adalah sumber fakta tahan lama. Redis hanya cache dan koordinasi. Skema saat ini menggabungkan tabel tenant bersama dengan UUID, foreign key, batas unik per tenant, nominal Rupiah sebagai bilangan bulat, kuantitas sampai tiga desimal, dan timestamp berzona.

## Fondasi yang aktif

Revisi `8d0821d0ce43` menyediakan pengguna, tenant, audit, pekerjaan dan checkpoint. Revisi `c617a30bf821` menambahkan profil usaha, cabang, katalog, pelanggan, pesanan, persediaan, pembayaran, pemasok, pembelian dan transaksi keuangan. Revisi `2a91d8c60f4e` mengaktifkan RLS pada 16 tabel operasional. Dua [migrasi berikutnya](MIGRATIONS.md) menambahkan siklus autentikasi, waktu pemenuhan pesanan dan rekaman workspace dengan RLS. Semua revisi bersifat aditif; revisi yang sudah diterapkan tidak diedit.

`financial_transactions` menjadi catatan transaksi keuangan tunggal untuk versi fondasi. `jobs` tetap menjadi unit eksekusi. Tabel checkpoint LangGraph tetap dimiliki integrasi checkpoint. Tidak ada tabel alternatif untuk buku besar, alur kerja, atau penghapusan privasi.

## Relasi tenant

Setiap tabel operasional baru menyimpan `tenant_id`. Foreign key gabungan `(tenant_id, parent_id)` menjaga anak dan induk dari tenant yang sama. Nilai tenant unik pada kode bisnis selalu dipasangkan dengan `tenant_id`. Tabel `tenants` dan tabel infrastruktur lama tidak diberi kebijakan baru.

RLS baru membaca tenant dari `app.tenant_id` yang disetel lokal dalam transaksi. Konteks kosong tidak cocok dengan tenant mana pun. Koneksi aplikasi yang memakai tabel ini kelak harus menyetel konteks dalam transaksi yang sama; layanan bisnis tersebut belum dibuat.

## Batas rancangan

Tabel `DESIGN_ONLY` dijabarkan dalam [rancangan relasional](DESIGN-ONLY-RELATIONS.md), tetapi belum ada di metadata SQLAlchemy atau migrasi. Implementasi baru harus menautkan kontrak fitur dan retensi sebelum migrasi. JSONB hanya untuk payload eksternal, hasil terbekukan, atau metadata terkontrol, bukan pengganti relasi.

[Daftar bagian](README.md)
