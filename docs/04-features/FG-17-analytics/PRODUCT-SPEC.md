# FG-17 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-ANA-001 · D2 · hasil mengecualikan pesanan batal
- TASK-ANA-002 · D2 · perbandingan mencantumkan periode, zona waktu, sumber, dan perubahan nilai

## Masalah dan hasil

USER perlu menghitung omzet pesanan terpenuhi per hari. Hasil yang harus diamati adalah **hasil mengecualikan pesanan batal**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-ANA-001](USER-FLOWS.md), aturan [BR-ANA-001](BUSINESS-RULES.md), dan kebutuhan [REQ-ANA-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan menghitung omzet pesanan terpenuhi per hari dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **zona waktu usaha belum ditetapkan** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
