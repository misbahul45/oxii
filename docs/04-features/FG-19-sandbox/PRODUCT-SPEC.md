# FG-19 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-SIM-001 · D2 · selisih margin tampil tanpa mengubah harga aktif
- TASK-SIM-002 · D2 · proyeksi dan asumsi tampil berdampingan tanpa mengubah data operasional

## Masalah dan hasil

USER perlu menguji kenaikan harga sepuluh persen. Hasil yang harus diamati adalah **selisih margin tampil tanpa mengubah harga aktif**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-SIM-001](USER-FLOWS.md), aturan [BR-SIM-001](BUSINESS-RULES.md), dan kebutuhan [REQ-SIM-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan menguji kenaikan harga sepuluh persen dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **biaya dasar tidak diketahui** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
