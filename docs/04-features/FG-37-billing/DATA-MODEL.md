# FG-37 · DATA-MODEL

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## TASK-SUB-001

`billing_subscriptions` menyimpan satu baris per periode. Pasangan `plan_id` dan `plan_version` mengikat harga dan hak ke revisi tetap. Constraint eksklusi GiST melarang dua periode aktif bertumpuk untuk bisnis yang sama. `cancel_at_period_end` mencegah perubahan baru sebelum akhir periode. Pembacaan menghitung kedaluwarsa dari batas eksklusif UTC.

`billing_subscription_commands` menyimpan aksi, waktu, ID permintaan, hash isi dan hasil perintah. Kunci primer terdiri dari bisnis, aktor dan hash kunci idempotensi. Klien hanya menerima ringkasan riwayat. RLS memakai `app.tenant_id` lokal transaksi. Trigger menolak perubahan dan penghapusan riwayat. Migrasi turun menghapus riwayat dan tanda pembatalan. Gunakan hanya dalam skema uji atau setelah rencana pemulihan data disetujui.

Sumber logis `usage_records`. Periksa status fisiknya di [cakupan tabel](../../06-database/TABLE-COVERAGE.md) sebelum menulis migrasi. Periksa versi usage_records dan izin dalam batas operasi yang sama. Catat hasil dan bukti audit sebelum mengirim sinyal. Kegagalan membatalkan seluruh perubahan.
