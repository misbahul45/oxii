# FG-01 · Spesifikasi produk

Pengunjung melihat harga per bisnis. Pendaftaran selalu menghasilkan USER.

- TASK-PUB-001 · D2 · tautan pendaftaran tampil tanpa sesi
- TASK-PUB-002 · D2 · tautan panduan dan privasi tampil tanpa sesi

## Masalah dan hasil

pengunjung perlu membuka ringkasan produk. Hasil yang harus diamati adalah **tautan pendaftaran tampil tanpa sesi**. Halaman bekerja tanpa login atau tenant, dan tidak membaca data privat.

## Alur dan batas

Alur utama [UF-PUB-001](USER-FLOWS.md), aturan [BR-PUB-001](BUSINESS-RULES.md), dan kebutuhan [REQ-PUB-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menampilkan informasi produk publik dan tautan pendaftaran yang dikonfigurasi.
- Menjelaskan kegagalan **tautan tujuan tidak tersedia** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
