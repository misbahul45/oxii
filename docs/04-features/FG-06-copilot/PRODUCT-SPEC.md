# FG-06 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-COP-001 · PM · jawaban mencantumkan kutipan dokumen aktif
- TASK-COP-002 · PM · jawaban menyertakan rujukan sumber berwenang dan batas kepastian
- TASK-CTX-001 · PM · Tolak ADMIN, akun nonaktif, bisnis asing, hak AI kosong dan kuota habis sebelum memanggil model
- TASK-EVL-001 · PM · Uji isolasi dua akun, batas iterasi, abstensi tanpa sumber dan pencegahan eksekusi mandiri

## Masalah dan hasil

USER perlu menanyakan kebijakan retur. Hasil yang harus diamati adalah **jawaban mencantumkan kutipan dokumen aktif**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-COP-001](USER-FLOWS.md), aturan [BR-COP-001](BUSINESS-RULES.md), dan kebutuhan [REQ-COP-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan menanyakan kebijakan retur dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **dokumen rujukan sudah dicabut** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
