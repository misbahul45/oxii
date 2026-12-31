# FG-22 · Spesifikasi produk

USER mengonfirmasi payload sendiri. Risiko tinggi memerlukan autentikasi ulang. Otorisasi independen eksternal tetap wajib.

- TASK-APR-001 · D1 · keputusan terikat pada versi payload dan identitas USER
- TASK-APR-002 · D1 · penolakan atau revisi tercatat dengan alasan dan versi sumber

## Masalah dan hasil

USER perlu meninjau usulan AI dan secara eksplisit mengonfirmasi atau menolaknya. Hasil yang harus diamati adalah **keputusan terikat pada versi payload dan identitas USER** dalam bisnis sendiri. Fitur bekerja pada bisnis aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-APR-001](USER-FLOWS.md), aturan [BR-APR-001](BUSINESS-RULES.md), dan kebutuhan [REQ-APR-001](../../registry/requirements.json) mengikat keputusan pada bisnis yang diresolusi server-side. AI mengusulkan tindakan. USER meninjau kartu persetujuan lalu mengonfirmasi atau menolak. Sistem memvalidasi status akun, kepemilikan bisnis, kebijakan, versi payload, hash integritas, dan otorisasi sebelum eksekusi. Sistem mencatat keputusan, hasil eksekusi, dan verifikasi outcome. Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif.

## Cakupan

- Menampilkan kartu persetujuan dengan deskripsi tindakan, bukti, asumsi, biaya, risiko, payload, versi payload, integritas, dan masa berlaku.
- Memastikan hanya USER pemilik bisnis yang dapat mengonfirmasi. USER lain dan ADMIN ditolak tanpa akses ke payload privat.
- Menjelaskan kegagalan versi berubah, konfirmasi kedaluwarsa, pembatalan, akun suspended, dan pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan, korelasi, hasil eksekusi, dan verifikasi outcome untuk audit.

Integrasi eksternal dan perubahan kontrak publik memerlukan review khusus. AI tidak dapat mengonfirmasi atau memberi otorisasi kepada dirinya sendiri.
