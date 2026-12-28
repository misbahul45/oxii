# FG-10 · Spesifikasi produk

## Masalah dan hasil

kasir perlu mengonfirmasi dua unit produk dalam pesanan. Hasil yang harus diamati adalah **pesanan menyimpan harga saat konfirmasi dan reservasi dua unit**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-SAL-001](USER-FLOWS.md), aturan [BR-SAL-001](BUSINESS-RULES.md), dan kebutuhan [REQ-SAL-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Membuat draft pesanan dengan customer, produk, dan kuantitas yang tervalidasi.
- Mengonfirmasi draft dengan pemeriksaan stok, harga satuan pada waktu konfirmasi, dan satu receipt reservasi melalui FG-14.
- Menjelaskan kegagalan **stok hanya satu unit** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
