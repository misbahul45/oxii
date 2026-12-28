# FG-27 · Spesifikasi produk

## Masalah dan hasil

editor perlu menautkan produk ke sumber pengetahuan. Hasil yang harus diamati adalah **relasi menyertakan bukti yang dapat dibuka**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-KGR-001](USER-FLOWS.md), aturan [BR-KGR-001](BUSINESS-RULES.md), dan kebutuhan [REQ-KGR-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan menautkan produk ke sumber pengetahuan dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **simpul tujuan sudah diarsipkan** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
