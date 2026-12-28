# ENGINEERING-LOOP

## Urutan kerja

1. Buka `docs/README.md`, `docs/INDEX.md`, dan `CURRENT-STATE.md`.
2. Pilih assignment aktif di registry. Baca spesifikasi, dependensi, acceptance criteria, BDD, kontrak data, ADR, dan scoped `AGENTS.md`.
3. Periksa Git, hasil kerja user, Definition of Ready, dan branch target.
4. Petakan dampak ke konsumen, tenant boundary, DB, indeks, kontrak, worker, dan pengujian.
5. Definisikan bukti sebelum perubahan. Tulis tes deterministik sebelum implementasi.
6. Buat perubahan terkecil yang memenuhi assignment. Jangan menyeberang ke fitur tetangga.
7. Jalankan pemeriksaan yang berlaku dalam Docker dan baca artefak yang berubah.
8. Sinkronkan registry, dokumentasi, serta bukti hasil.
9. Serahkan perubahan untuk review. Project Manager memutus merge dan memperbarui status proyek.

Satu unit perubahan harus berakhir dengan pemeriksaan yang bisa diulang. Catat hasil nyata, termasuk gagal, tidak dijalankan, dan blocked.

[Daftar bagian](README.md)
