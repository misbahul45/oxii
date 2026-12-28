# Pengujian basis data

Eksekusi hanya di container API. [Tes fondasi](../../../apps/api/tests/test_foundation.py) memeriksa migrasi, integritas relasi, RLS dengan role non-owner disposable, koneksi setelah rollback dan konkurensi stok.

| DB-T-01 | Upgrade/downgrade dalam schema sementara tanpa menghapus schema aplikasi |
| DB-T-02 | Metadata ORM cocok dengan tabel, kolom dan nullability hasil migrasi |
| DB-T-03 | Unik per tenant dan FK gabungan menolak referensi silang tenant |
| DB-T-04 | CHECK menolak status, nominal dan kuantitas yang tidak valid |
| DB-T-05 | Role non-owner tanpa BYPASSRLS hanya membaca dan mengubah tenant aktif |
| DB-T-06 | Konteks kosong menolak baca/tulis; rollback membersihkan konteks saat koneksi dipakai ulang |
| DB-T-07 | Dua koneksi berebut satu unit menghasilkan satu sukses dan satu konflik |

Kebijakan RLS tidak diuji dengan role `oxii` superuser. Status hasil aktual ada di [laporan verifikasi](../../06-database/DATABASE-VERIFICATION.md).

[Pengujian](../README.md)
