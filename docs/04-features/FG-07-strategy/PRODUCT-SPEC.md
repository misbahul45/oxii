# FG-07 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-STR-001 · D2 · rencana mencatat selisih dari margin awal
- TASK-STR-002 · D2 · kemajuan dihitung dari baseline, target, dan periode yang disepakati

## Masalah dan hasil

USER perlu menentukan target margin dan tenggat. Hasil yang harus diamati adalah **rencana mencatat selisih dari margin awal**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-STR-001](USER-FLOWS.md), aturan [BR-STR-001](BUSINESS-RULES.md), dan kebutuhan [REQ-STR-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan menentukan target margin dan tenggat dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **tenggat sudah lewat** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
