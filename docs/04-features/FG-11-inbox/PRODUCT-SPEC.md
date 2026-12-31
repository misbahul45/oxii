# FG-11 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-INB-001 · D2 · riwayat tampil pada satu pelanggan yang dipilih

## Masalah dan hasil

USER perlu menautkan percakapan ke pelanggan. Hasil yang harus diamati adalah **riwayat tampil pada satu pelanggan yang dipilih**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-INB-001](USER-FLOWS.md), aturan [BR-INB-001](BUSINESS-RULES.md), dan kebutuhan [REQ-INB-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan menautkan percakapan ke pelanggan dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **nomor cocok dengan dua pelanggan** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
