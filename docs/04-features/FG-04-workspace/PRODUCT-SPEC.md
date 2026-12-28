# FG-04 · Spesifikasi produk

## Masalah dan hasil

pemilik perlu memilih ruang kerja berdasarkan slug. Hasil yang harus diamati adalah **hanya data ruang kerja terpilih yang tampil**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-WSP-001](USER-FLOWS.md), aturan [BR-WSP-001](BUSINESS-RULES.md), dan kebutuhan [REQ-WSP-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan memilih ruang kerja berdasarkan slug dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **keanggotaan dicabut** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
