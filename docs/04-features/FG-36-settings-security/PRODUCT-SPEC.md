# FG-36 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-SEC-001 · D1 · riwayat mencatat pencabutan dan tujuan pemrosesan
- TASK-SEC-002 · D1 · pemrosesan opsional berikutnya berhenti dan status persetujuan terbaru tercatat

## Masalah dan hasil

USER perlu mencabut izin pemrosesan opsional. Hasil yang harus diamati adalah **riwayat mencatat pencabutan dan tujuan pemrosesan**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-SEC-001](USER-FLOWS.md), aturan [BR-SEC-001](BUSINESS-RULES.md), dan kebutuhan [REQ-SEC-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan mencabut izin pemrosesan opsional dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **tujuan pemrosesan tidak dikenal** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
