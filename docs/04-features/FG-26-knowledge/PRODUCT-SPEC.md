# FG-26 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-KNO-001 · PM · pencarian mengutip versi yang diterbitkan
- TASK-KNO-002 · PM · versi lama tidak dipakai pada pencarian baru dan tetap dapat diaudit

## Masalah dan hasil

USER perlu menerbitkan revisi panduan retur. Hasil yang harus diamati adalah **pencarian mengutip versi yang diterbitkan**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-KNO-001](USER-FLOWS.md), aturan [BR-KNO-001](BUSINESS-RULES.md), dan kebutuhan [REQ-KNO-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan menerbitkan revisi panduan retur dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **dokumen sumber kosong** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
