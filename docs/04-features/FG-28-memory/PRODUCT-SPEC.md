# FG-28 · Spesifikasi produk

## Masalah dan hasil

pemilik perlu mengonfirmasi preferensi dengan bukti. Hasil yang harus diamati adalah **memori dapat ditinjau dan dicabut**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-MEM-001](USER-FLOWS.md), aturan [BR-MEM-001](BUSINESS-RULES.md), dan kebutuhan [REQ-MEM-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan mengonfirmasi preferensi dengan bukti dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **bukti tidak lagi tersedia** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
