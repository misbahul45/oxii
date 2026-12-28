# FG-32 · Spesifikasi produk

## Masalah dan hasil

operator perlu memeriksa baris impor SKU. Hasil yang harus diamati adalah **pratinjau memisahkan konflik sebelum penerapan**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-SYN-001](USER-FLOWS.md), aturan [BR-SYN-001](BUSINESS-RULES.md), dan kebutuhan [REQ-SYN-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan memeriksa baris impor SKU dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **kolom SKU hilang** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
