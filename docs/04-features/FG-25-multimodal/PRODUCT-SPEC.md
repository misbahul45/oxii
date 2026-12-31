# FG-25 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-MED-001 · D3 · pratinjau menunggu konfirmasi tanpa pembukuan
- TASK-MED-002 · D3 · koreksi tampil pada pratinjau sebelum disimpan

## Masalah dan hasil

USER perlu mengunggah foto nota. Hasil yang harus diamati adalah **pratinjau menunggu konfirmasi tanpa pembukuan**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-MED-001](USER-FLOWS.md), aturan [BR-MED-001](BUSINESS-RULES.md), dan kebutuhan [REQ-MED-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan mengunggah foto nota dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **isi berkas berbeda dari tipe deklarasi** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
