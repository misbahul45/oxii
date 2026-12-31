# FG-35 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-NTF-001 · D1 · jumlah belum dibaca berkurang sekali
- TASK-NTF-002 · D1 · hanya kategori terpilih yang dikirim dan preferensi tersimpan per pengguna

## Masalah dan hasil

USER perlu menandai pemberitahuan sebagai dibaca. Hasil yang harus diamati adalah **jumlah belum dibaca berkurang sekali**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-NTF-001](USER-FLOWS.md), aturan [BR-NTF-001](BUSINESS-RULES.md), dan kebutuhan [REQ-NTF-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan menandai pemberitahuan sebagai dibaca dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **pemberitahuan milik akun lain** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
