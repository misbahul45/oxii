# FG-37 · Spesifikasi produk

## Masalah dan hasil

pemilik perlu memeriksa konsumsi kuota bulanan. Hasil yang harus diamati adalah **sisa kuota memakai hak paket periode aktif**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-BIL-001](USER-FLOWS.md), aturan [BR-BIL-001](BUSINESS-RULES.md), dan kebutuhan [REQ-BIL-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan memeriksa konsumsi kuota bulanan dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **periode langganan tumpang tindih** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
