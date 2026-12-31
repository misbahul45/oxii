# FG-30 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-LRN-001 · PM · hipotesis menautkan bukti tanpa mengubah kebijakan aktif
- TASK-LRN-002 · PM · hipotesis mencatat bukti, peninjau, versi kebijakan, dan keputusan

## Masalah dan hasil

USER perlu mencatat hipotesis dari evaluasi. Hasil yang harus diamati adalah **hipotesis menautkan bukti tanpa mengubah kebijakan aktif**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-LRN-001](USER-FLOWS.md), aturan [BR-LRN-001](BUSINESS-RULES.md), dan kebutuhan [REQ-LRN-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan mencatat hipotesis dari evaluasi dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **evaluasi belum lengkap** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
