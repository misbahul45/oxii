# Migrasi

4a7fb5bcba8f → 8d0821d0ce43 → c617a30bf821. Setup Compose memakai postgres. Downgrade menghapus tabel baru sehingga hanya boleh diuji di skema sementara. Untuk data nyata gunakan perbaikan maju dan cadangan teruji.

Alembic adalah satu-satunya sistem migrasi. Graf saat ini linear: `4a7fb5bcba8f` → `8d0821d0ce43` → `c617a30bf821` → `2a91d8c60f4e`. Jangan mengedit revision yang pernah diterapkan; koreksi dibuat sebagai revision baru. Hindari downgrade pada database bersama. Uji upgrade dan downgrade hanya terhadap schema disposable yang dibuat oleh tes.

Saat Alembic CLI dipanggil, `DATABASE_DIRECT_URL` menggantikan URL fallback di `alembic.ini` bila variabel tersedia. Pemanggilan programmatic mempertahankan URL atau koneksi yang telah dipasok pemanggil. URL migrasi memakai driver psycopg sinkron.

Tes migrasi menetapkan schema unik, mengupgrade melalui head dan memeriksa kolom metadata. Tes siklus migrasi menurunkan hanya schema sementara lalu mengupgrade kembali. Perubahan data dan schema default tidak dihapus oleh tes.

Setiap migrasi baru harus memiliki `down_revision` head tunggal, operasi downgrade yang simetris untuk penggunaan disposable, constraint bernama, serta bukti integritas. RLS tidak diaktifkan pada tabel runtime lama sampai jalur konteks dan role runtime terbukti kompatibel.
