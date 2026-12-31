# FG-31 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-INT-001 · D3 · koneksi mencatat cakupan dan waktu persetujuan
- TASK-INT-002 · D3 · rujukan kredensial dicabut dan sinkronisasi berikutnya berhenti

## Masalah dan hasil

USER perlu mengizinkan koneksi baca katalog. Hasil yang harus diamati adalah **koneksi mencatat cakupan dan waktu persetujuan**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-INT-001](USER-FLOWS.md), aturan [BR-INT-001](BUSINESS-RULES.md), dan kebutuhan [REQ-INT-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan mengizinkan koneksi baca katalog dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **penyedia meminta izin tulis** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
