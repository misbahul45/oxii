# FG-34 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-POL-001 · D1 · versi kebijakan baru berlaku untuk usulan berikutnya
- TASK-POL-002 · D1 · evaluasi baru memakai revisi aktif dan keputusan lama tetap dapat diaudit

## Masalah dan hasil

USER perlu menetapkan batas persetujuan pengeluaran. Hasil yang harus diamati adalah **versi kebijakan baru berlaku untuk usulan berikutnya**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-POL-001](USER-FLOWS.md), aturan [BR-POL-001](BUSINESS-RULES.md), dan kebutuhan [REQ-POL-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan menetapkan batas persetujuan pengeluaran dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **nilai ambang negatif** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
