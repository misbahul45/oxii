# FG-03 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-ONB-001 · D1 · profil menyimpan jawaban yang dikonfirmasi
- TASK-ONB-002 · D1 · nama, kategori, lokasi, dan target usaha tersimpan sebagai draf onboarding

## Masalah dan hasil

USER perlu mengonfirmasi jenis usaha dan target omzet. Hasil yang harus diamati adalah **profil menyimpan jawaban yang dikonfirmasi**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-ONB-001](USER-FLOWS.md), aturan [BR-ONB-001](BUSINESS-RULES.md), dan kebutuhan [REQ-ONB-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan mengonfirmasi jenis usaha dan target omzet dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **target omzet negatif** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
