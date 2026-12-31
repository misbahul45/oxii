# Spesifikasi BDD

Simpan Gherkin per feature di `docs/04-features/FG-xx-*/bdd/`. Gunakan keyword Gherkin bahasa Inggris dan deskripsi bisnis Bahasa Indonesia. Tag `@FG`, `@UF`, `@BDD`, prioritas, dan kategori test harus merujuk ID registri.

Skenario meliputi jalur sukses, alternatif, kosong, input invalid/boundary, izin, isolasi bisnis, konkurensi, idempotensi, timeout, cancel, expiry, partial failure, recovery, stale approval, AI uncertainty, dan audit sesuai risiko feature. Model target memakai actor `USER` dan `ADMIN`. Skenario workspace dan team lama ditandai retired, bukan active product.

Jangan membuat passing step definition yang hanya mencocokkan teks atau tidak memeriksa efek. Status business BDD tetap `SPECIFIED_NOT_IMPLEMENTED` sampai implementasi feature ditugaskan. Validasi syntax boleh dijalankan terpisah dari validasi behavior.

[Matriks cakupan](../TEST-COVERAGE-MATRIX.md)

[Pengujian](../README.md)
