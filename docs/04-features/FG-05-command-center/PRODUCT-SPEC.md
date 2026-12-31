# FG-05 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-CMD-001 · D2 · kartu omzet menyertakan periode dan sumber
- TASK-CMD-002 · D2 · ringkasan menampilkan periode, zona waktu, dan sumber metrik yang dipilih

## Masalah dan hasil

USER perlu memilih periode ringkasan penjualan. Hasil yang harus diamati adalah **kartu omzet menyertakan periode dan sumber**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-CMD-001](USER-FLOWS.md), aturan [BR-CMD-001](BUSINESS-RULES.md), dan kebutuhan [REQ-CMD-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan memilih periode ringkasan penjualan dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **periode terbalik** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
