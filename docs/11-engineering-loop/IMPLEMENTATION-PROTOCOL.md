# IMPLEMENTATION-PROTOCOL

1. Pastikan assignment, branch dan allowed paths sesuai registry. Jangan menghapus atau menimpa pekerjaan user.
2. Baca aturan lokal dan pilih playbook PStack yang cocok. Sebelum menulis logic, sebutkan data shape dan owner-nya.
3. Tambah uji perilaku untuk aturan deterministik. Jalankan tes gagal yang menunjukkan bug atau kriteria belum dipenuhi.
4. Buat perubahan per unit verifikasi. Untuk schema, tambahkan Alembic revision baru. Jangan mengedit revision yang diterapkan.
5. Jalankan uji yang relevan di Docker, lalu periksa diff dan output artefak.
6. Sinkronkan dokumen dan traceability. Serahkan hasil dan risiko untuk review.

Fitur lintas web/API mengikuti urutan kontrak data, migration, API, generated client, lalu web. Generated client tidak diedit manual.

[Daftar bagian](README.md)
