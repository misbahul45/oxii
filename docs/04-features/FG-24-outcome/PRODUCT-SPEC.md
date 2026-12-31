# FG-24 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-OUT-001 · D2 · evaluasi mencatat selisih dan jendela pengukuran
- TASK-OUT-002 · D2 · umpan balik terhubung ke jendela ukur, hasil, dan tindakan asal

## Masalah dan hasil

USER perlu membandingkan hasil tindakan dengan target. Hasil yang harus diamati adalah **evaluasi mencatat selisih dan jendela pengukuran**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-OUT-001](USER-FLOWS.md), aturan [BR-OUT-001](BUSINESS-RULES.md), dan kebutuhan [REQ-OUT-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan membandingkan hasil tindakan dengan target dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **jendela pengukuran belum selesai** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
