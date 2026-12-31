# Pengujian basis data

Eksekusi hanya di container API. [Tes fondasi](../../../apps/api/tests/test_foundation.py) memeriksa migrasi, integritas relasi, RLS dengan role non-owner disposable, koneksi setelah rollback dan konkurensi stok.

| DB-T-01 | Upgrade/downgrade dalam schema sementara tanpa menghapus schema aplikasi |
| DB-T-02 | Metadata ORM cocok dengan tabel, kolom dan nullability hasil migrasi |
| DB-T-03 | Unik per bisnis dan FK gabungan menolak referensi silang bisnis |
| DB-T-04 | CHECK menolak status, nominal dan kuantitas yang tidak valid |
| DB-T-05 | Role non-owner tanpa BYPASSRLS hanya membaca dan mengubah bisnis aktif |
| DB-T-06 | Konteks kosong menolak baca/tulis; rollback membersihkan konteks saat koneksi dipakai ulang |
| DB-T-07 | Dua koneksi berebut satu unit menghasilkan satu sukses dan satu konflik |
| DB-T-08 | CHECK dan enum hanya menerima role aplikasi `ADMIN` dan `USER` |
| DB-T-09 | Unique `owner_user_id` dan transaksi konkurensi mencegah dua bisnis untuk satu USER |
| DB-T-10 | Period subscription tidak overlap dan `(provider, delivery_id)` mencegah callback ganda |
| DB-T-11 | Usage counter atomik tidak melebihi kuota dan retry operation tidak menggandakan record |
| DB-T-12 | Restricted runtime identity tidak membaca bisnis lain dan ADMIN tidak mendapat bypass RLS |
| DB-T-13 | Pooled connection tidak membawa konteks bisnis ke transaksi berikutnya |

Kebijakan RLS tidak diuji dengan role `oxii` superuser atau identity `BYPASSRLS`. ADMIN memakai batas query platform yang eksplisit, bukan akses tidak terbatas ke data pelanggan. Cakupan target dan status perencanaan ada di [regresi dua peran](../TWO-ROLE-REGRESSION-AND-E2E.md). Status hasil aktual baseline ada di [laporan verifikasi](../../06-database/DATABASE-VERIFICATION.md).

[Pengujian](../README.md)
