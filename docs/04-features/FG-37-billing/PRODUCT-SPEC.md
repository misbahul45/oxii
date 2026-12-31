# FG-37 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-BIL-001 · D3 · sisa kuota memakai hak paket periode aktif
- TASK-BIL-002 · D3 · aksi di atas kuota ditolak dengan informasi pemakaian dan pilihan paket
- TASK-PLN-001 · D3 · Versi harga lama tetap dapat diaudit dan paket tidak mengubah peran
- TASK-SUB-001 · D3 · Periode aktif tidak bertumpuk dan perubahan paket berlaku pada waktu efektif
- TASK-PAY-001 · D3 · Callback sah ganda atau terlambat tidak menggandakan pembayaran
- TASK-MTR-001 · D3 · Permintaan serentak tidak melampaui batas dan retry dihitung sekali

## Masalah dan hasil

USER perlu memeriksa konsumsi kuota bulanan. Hasil yang harus diamati adalah **sisa kuota memakai hak paket periode aktif**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-BIL-001](USER-FLOWS.md), aturan [BR-BIL-001](BUSINESS-RULES.md), dan kebutuhan [REQ-BIL-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan memeriksa konsumsi kuota bulanan dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **periode langganan tumpang tindih** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
