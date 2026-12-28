# FG-21 · Spesifikasi produk

## Masalah dan hasil

manajer perlu mengajukan perubahan harga beserta alasan. Hasil yang harus diamati adalah **usulan berversi menunggu keputusan tanpa efek eksternal**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-ACT-001](USER-FLOWS.md), aturan [BR-ACT-001](BUSINESS-RULES.md), dan kebutuhan [REQ-ACT-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan mengajukan perubahan harga beserta alasan dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **harga usulan negatif** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
