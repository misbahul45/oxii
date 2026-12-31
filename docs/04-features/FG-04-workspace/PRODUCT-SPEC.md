# FG-04 · Spesifikasi produk

Bisnis Saya. D1 menentukan bisnis dari sesi. WSP-001 dan WSP-002 hanya arsip.


- TASK-BIZ-001 · D1 · Dua registrasi serentak menghasilkan satu bisnis, akses silang ditolak
- TASK-PRF-001 · D1 · Profil tersimpan tanpa pemilih slug, undangan dan rute ganti bisnis ditutup
- TASK-ISO-001 · D1 · Konflik multi-bisnis masuk karantina, transaksi lama utuh dan RLS menolak akun kedua

## Arsip sebelum migrasi dan referensi ID

## Masalah dan hasil

pemilik perlu memilih ruang kerja berdasarkan slug. Hasil yang harus diamati adalah **hanya data ruang kerja terpilih yang tampil**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-WSP-001](USER-FLOWS.md), aturan [BR-WSP-001](BUSINESS-RULES.md), dan kebutuhan [REQ-WSP-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan memilih ruang kerja berdasarkan slug dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **keanggotaan dicabut** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
