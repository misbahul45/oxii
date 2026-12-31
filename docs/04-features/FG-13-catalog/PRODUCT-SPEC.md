# FG-13 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-PRD-001 · D2 · produk muncul tepat sekali saat dicari lewat SKU
- TASK-PRD-002 · D2 · produk tidak tersedia untuk pesanan baru dan tetap ada di riwayat

## Masalah dan hasil

USER perlu mendaftarkan SKU dan nama produk. Hasil yang harus diamati adalah **produk muncul tepat sekali saat dicari lewat SKU**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-PRD-001](USER-FLOWS.md), aturan [BR-PRD-001](BUSINESS-RULES.md), dan kebutuhan [REQ-PRD-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan mendaftarkan SKU dan nama produk dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **SKU sudah digunakan** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
