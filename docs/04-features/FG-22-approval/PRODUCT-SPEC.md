# FG-22 · Spesifikasi produk

## Masalah dan hasil

penyetuju perlu menyetujui versi usulan yang ditampilkan. Hasil yang harus diamati adalah **keputusan terikat pada versi dan identitas penyetuju**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-APR-001](USER-FLOWS.md), aturan [BR-APR-001](BUSINESS-RULES.md), dan kebutuhan [REQ-APR-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan menyetujui versi usulan yang ditampilkan dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **versi berubah saat ditinjau** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
