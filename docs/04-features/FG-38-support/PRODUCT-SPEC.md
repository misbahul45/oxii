# FG-38 · Spesifikasi produk

USER membuka tiket sendiri. ADMIN membalas melalui akses terbatas.

- TASK-SUP-001 · D3 · tiket memiliki nomor pelacakan tanpa akses otomatis ke data
- TASK-SUP-002 · D3 · tiket menyimpan ringkasan tersunting tanpa kredensial atau token
- TASK-TKT-001 · D3 · Hanya pembuka tiket dapat membaca balasan dan lampiran telah disaring

## Masalah dan hasil

USER perlu membuka tiket dengan kode insiden. Hasil yang harus diamati adalah **tiket memiliki nomor pelacakan tanpa akses otomatis ke data**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-SUP-001](USER-FLOWS.md), aturan [BR-SUP-001](BUSINESS-RULES.md), dan kebutuhan [REQ-SUP-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan membuka tiket dengan kode insiden dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **lampiran mengandung rahasia** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
