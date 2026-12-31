# FG-29 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-PER-001 · PM · urutan tersimpan hanya untuk akun sendiri
- TASK-PER-002 · PM · urutan kartu dan kepadatan informasi kembali ke nilai awal tanpa mengubah data usaha

## Masalah dan hasil

USER perlu memilih urutan kartu ringkasan. Hasil yang harus diamati adalah **urutan tersimpan hanya untuk akun sendiri**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-PER-001](USER-FLOWS.md), aturan [BR-PER-001](BUSINESS-RULES.md), dan kebutuhan [REQ-PER-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan memilih urutan kartu ringkasan dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **kartu tidak diizinkan** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
