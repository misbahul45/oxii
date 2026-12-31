# FG-12 · Spesifikasi produk

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-CUS-001 · D2 · kode dapat dicari dalam ruang kerja
- TASK-CUS-002 · D2 · kontak baru tersimpan dan perubahan sensitif diaudit

## Masalah dan hasil

USER perlu mencatat nama dan kode pelanggan. Hasil yang harus diamati adalah **kode dapat dicari dalam ruang kerja**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-CUS-001](USER-FLOWS.md), aturan [BR-CUS-001](BUSINESS-RULES.md), dan kebutuhan [REQ-CUS-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menjalankan mencatat nama dan kode pelanggan dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **kode pelanggan telah dipakai** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.
