# FG-09 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-CAM-001 · D2 · draf memuat sasaran tanpa mengirim pesan
- TASK-CAM-002 · D2 · kampanye hanya dijadwalkan setelah tinjauan dan pemeriksaan anggaran

## Masalah dan hasil

USER perlu menyusun kampanye dengan batas biaya. Hasil yang harus diamati adalah **draf memuat sasaran tanpa mengirim pesan**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-CAM-001](USER-FLOWS.md), aturan [BR-CAM-001](BUSINESS-RULES.md), dan kebutuhan [REQ-CAM-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan menyusun kampanye dengan batas biaya dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **biaya melebihi batas** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
