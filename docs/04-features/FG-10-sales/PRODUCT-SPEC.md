# FG-10 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-SAL-001 · D2 · pesanan menyimpan harga saat konfirmasi dan reservasi dua unit
- TASK-SAL-002 · D2 · pesanan dibatalkan dan reservasi stok dilepas satu kali
- TASK-SAL-003 · D2 · pembayaran, mata uang, waktu, dan status terhubung ke pesanan yang benar
- TASK-SAL-004 · D2 · retur merujuk barang yang dipenuhi dan refund tidak melebihi pembayaran tertangkap
- TASK-SAL-005 · D2 · status pemenuhan dan bukti pengiriman terhubung ke pesanan dan tenant yang sama

## Masalah dan hasil

USER perlu mengonfirmasi dua unit produk dalam pesanan. Hasil yang harus diamati adalah **pesanan menyimpan harga saat konfirmasi dan reservasi dua unit**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-SAL-001](USER-FLOWS.md), aturan [BR-SAL-001](BUSINESS-RULES.md), dan kebutuhan [REQ-SAL-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Membuat draft pesanan dengan customer, produk, dan kuantitas yang tervalidasi.
- Mengonfirmasi draft dengan pemeriksaan stok, harga satuan pada waktu konfirmasi, dan satu receipt reservasi melalui FG-14.
- Menjelaskan kegagalan **stok hanya satu unit** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
