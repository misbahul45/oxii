# Migrasi

Graf Alembic memiliki satu head. Urutan revisi berlaku untuk PostgreSQL lokal.

`4a7fb5bcba8f` → `8d0821d0ce43` → `c617a30bf821` → `2a91d8c60f4e` → `b7f1c4d92e30` → `c236ed9b7a01`

Revisi `b7f1c4d92e30` menambah lima tabel autentikasi dan `users.email_verified_at`. Revisi `c236ed9b7a01` menambah `workspace_records` dengan RLS dan `orders.fulfilled_at`. Kedua kolom waktu boleh kosong. Jangan mengubah revisi yang pernah diterapkan. Uji downgrade hanya di skema sementara karena operasi tersebut menghapus data. Gunakan perbaikan maju dan cadangan teruji untuk data nyata.

Saat Alembic CLI dipanggil, `DATABASE_DIRECT_URL` menggantikan URL fallback di `alembic.ini` bila variabel tersedia. Pemanggilan programmatic mempertahankan URL atau koneksi yang telah dipasok pemanggil. URL migrasi memakai driver psycopg sinkron.

Tes migrasi menetapkan schema unik, mengupgrade melalui head dan memeriksa kolom metadata. Tes siklus migrasi menurunkan hanya schema sementara lalu mengupgrade kembali. Perubahan data dan schema default tidak dihapus oleh tes.

Setiap migrasi baru harus memiliki `down_revision` head tunggal, operasi downgrade yang simetris untuk penggunaan disposable, constraint bernama, serta bukti integritas. RLS tidak diaktifkan pada tabel runtime lama sampai jalur konteks dan role runtime terbukti kompatibel.
