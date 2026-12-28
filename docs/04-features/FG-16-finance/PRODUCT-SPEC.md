# FG-16 · Spesifikasi produk

## Masalah dan hasil

bendahara perlu membukukan pengeluaran Rp25000. Hasil yang harus diamati adalah **saldo akun berkurang tepat Rp25000**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-FIN-001](USER-FLOWS.md), aturan [BR-FIN-001](BUSINESS-RULES.md), dan kebutuhan [REQ-FIN-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan membukukan pengeluaran Rp25000 dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **referensi transaksi telah dibukukan** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
