# FG-15 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-PUR-001 · D2 · total mengikuti kuantitas dikali harga tanpa menambah stok
- TASK-PUR-002 · D2 · jumlah diterima dan sisa pesanan pembelian tercatat terpisah

## Masalah dan hasil

USER perlu mencatat pesanan pembelian ke pemasok. Hasil yang harus diamati adalah **total mengikuti kuantitas dikali harga tanpa menambah stok**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-PUR-001](USER-FLOWS.md), aturan [BR-PUR-001](BUSINESS-RULES.md), dan kebutuhan [REQ-PUR-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan mencatat pesanan pembelian ke pemasok dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **kuantitas bernilai nol** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
