# FG-07 · Spesifikasi produk

## Masalah dan hasil

pemilik perlu menentukan target margin dan tenggat. Hasil yang harus diamati adalah **rencana mencatat selisih dari margin awal**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-STR-001](USER-FLOWS.md), aturan [BR-STR-001](BUSINESS-RULES.md), dan kebutuhan [REQ-STR-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan menentukan target margin dan tenggat dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **tenggat sudah lewat** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
