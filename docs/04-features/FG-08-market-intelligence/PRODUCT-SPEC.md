# FG-08 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-MKT-001 · D2 · observasi menampilkan tanggal dan asal harga
- TASK-MKT-002 · D2 · perbandingan menunjukkan produk, harga, sumber, dan waktu observasi

## Masalah dan hasil

USER perlu mencatat harga pesaing beserta sumber. Hasil yang harus diamati adalah **observasi menampilkan tanggal dan asal harga**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-MKT-001](USER-FLOWS.md), aturan [BR-MKT-001](BUSINESS-RULES.md), dan kebutuhan [REQ-MKT-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan mencatat harga pesaing beserta sumber dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **sumber tidak diberikan** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
