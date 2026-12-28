# FG-06 · Spesifikasi produk

## Masalah dan hasil

pemilik perlu menanyakan kebijakan retur. Hasil yang harus diamati adalah **jawaban mencantumkan kutipan dokumen aktif**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-COP-001](USER-FLOWS.md), aturan [BR-COP-001](BUSINESS-RULES.md), dan kebutuhan [REQ-COP-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan menanyakan kebijakan retur dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **dokumen rujukan sudah dicabut** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
