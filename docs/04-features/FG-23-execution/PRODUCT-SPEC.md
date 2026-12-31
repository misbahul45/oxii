# FG-23 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-EXE-001 · PM · satu pekerjaan memiliki bukti hasil untuk versi tersebut
- TASK-EXE-002 · PM · langkah gagal dilanjutkan tanpa mengulang langkah yang sudah selesai

## Masalah dan hasil

USER perlu menjalankan usulan yang disetujui. Hasil yang harus diamati adalah **satu pekerjaan memiliki bukti hasil untuk versi tersebut**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-EXE-001](USER-FLOWS.md), aturan [BR-EXE-001](BUSINESS-RULES.md), dan kebutuhan [REQ-EXE-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan menjalankan usulan yang disetujui dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **persetujuan kedaluwarsa** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
