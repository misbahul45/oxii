# REMAINING-RISKS

## Risiko

- Role aplikasi lokal adalah superuser/BYPASSRLS. Role produksi dan pemisahan table owner belum diperiksa.
- `open_context` pada workspace mengatur `app.tenant_id` untuk transaksi lokal. Jalur aplikasi dan worker lain masih memerlukan bukti dengan role terbatas.
- GUC tenant bisa diubah oleh koneksi bercredential; RLS bukan autentikasi. Middleware harus mengatur tenant sesudah verifikasi izin.
- Saldo aktif belum mencakup lokasi/gudang. Transfer perlu desain tabel serta aturan ledger sebelum implementasi.
- Data retention untuk customer, conversation, import, document, audit, dan memory masih perlu disetujui.
- Test concurrency membuktikan statement saldo bersyarat, bukan order confirmation service, retry policy, atau idempotency domain lengkap.
- EXPLAIN lokal memakai dataset kecil. Tidak ada benchmark atau data representatif.
- Backup restore, produksi, deployment, dan role produksi tidak diverifikasi.

Drift OpenAPI `GET /ready` sudah tidak menjadi risiko aktif. Verifikasi kontrak, quality gate, dan E2E lulus setelah stack Docker dibangun ulang. Jangan menutup risiko RLS hanya karena policy ada. Tutup setelah kontrak dan bukti runtime tersedia.

[Daftar bagian](README.md)
