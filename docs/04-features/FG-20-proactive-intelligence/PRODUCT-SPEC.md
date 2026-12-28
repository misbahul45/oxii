# FG-20 · Spesifikasi produk

## Masalah dan hasil

pemilik perlu meninjau sinyal penurunan omzet. Hasil yang harus diamati adalah **peringatan menunjukkan nilai awal dan selisih**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-SIG-001](USER-FLOWS.md), aturan [BR-SIG-001](BUSINESS-RULES.md), dan kebutuhan [REQ-SIG-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan meninjau sinyal penurunan omzet dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **periode pembanding kosong** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
