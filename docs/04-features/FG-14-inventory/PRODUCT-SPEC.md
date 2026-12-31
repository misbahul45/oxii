# FG-14 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-INV-001 · D2 · stok tersedia nol dan stok fisik tetap satu
- TASK-INV-002 · D2 · stok tersedia bertambah satu kali dan riwayat pergerakan tetap utuh
- TASK-INV-003 · D2 · mutasi keluar dan masuk seimbang dalam satu transaksi dan riwayat tetap utuh
- TASK-INV-004 · D2 · selisih menghasilkan adjustment terlacak tanpa menghapus riwayat pergerakan

## Masalah dan hasil

USER perlu mencadangkan satu unit stok terakhir. Hasil yang harus diamati adalah **stok tersedia nol dan stok fisik tetap satu**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-INV-001](USER-FLOWS.md), aturan [BR-INV-001](BUSINESS-RULES.md), dan kebutuhan [REQ-INV-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan mencadangkan satu unit stok terakhir dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **stok telah dicadangkan pesanan lain** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
