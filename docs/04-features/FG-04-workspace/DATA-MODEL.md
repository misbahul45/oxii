# FG-04 · DATA-MODEL

Bisnis Saya. D1 menentukan bisnis dari sesi. WSP-001 dan WSP-002 hanya arsip.



## Arsip sebelum migrasi dan referensi ID

Migrasi `c236ed9b7a01` menambahkan `workspace_records` untuk operasi lokal. Kunci gabungan `tenant_id, kind, id` memisahkan objek dan bukti idempotensi per tenant. Kolom JSONB `payload` menyimpan data sesuai jenis operasi. Layanan memeriksa sesi dan peran, lalu menulis rekaman dan audit dalam satu transaksi. RLS memakai `app.tenant_id` pada transaksi tersebut. Penyimpanan lokal ini belum menetapkan kontrak produksi atau masa retensi.

Sumber logis `tenants`. Periksa status fisiknya di [cakupan tabel](../../06-database/TABLE-COVERAGE.md) sebelum menulis migrasi. Periksa versi tenants dan izin dalam batas operasi yang sama. Catat hasil dan bukti audit sebelum mengirim sinyal. Kegagalan membatalkan seluruh perubahan.
