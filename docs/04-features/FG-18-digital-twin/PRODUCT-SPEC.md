# FG-18 · Spesifikasi produk

## Masalah dan hasil

analis perlu membekukan kondisi bisnis per tanggal. Hasil yang harus diamati adalah **snapshot mencatat versi metrik dan waktu potong**. Snapshot mengikat tenant, waktu potong, zona waktu, dan versi sumber. Data yang datang kemudian tidak mengubah artefak yang sudah dibekukan.

## Alur dan batas

Alur utama [UF-TWN-001](USER-FLOWS.md), aturan [BR-TWN-001](BUSINESS-RULES.md), dan kebutuhan [REQ-TWN-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menghasilkan snapshot deterministik yang dapat direproduksi dari versi sumber yang sama.
- Menjelaskan kegagalan **metrik berasal dari periode berbeda** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
