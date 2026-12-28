# IDEMPOTENCY

`idempotency_keys` berstatus DESIGN_ONLY dan tidak bersaing dengan `jobs.idempotency_key`. Tabel ini disediakan untuk mutasi domain yang belum memiliki penyimpanan klaim tersendiri.

Kunci unik `(tenant_id, operation, key_hash)`. Simpan hash key, bukan key mentah. Simpan fingerprint request canonical, status `processing|succeeded|failed_retryable|failed_final`, result type/id, timestamps, expiry dan jumlah percobaan. Claim dimulai dengan insert unik dalam transaksi; konflik key dengan fingerprint berbeda ditolak. Fingerprint sama dan sukses mengembalikan referensi hasil yang sama. Kegagalan retryable harus melepaskan klaim atau memperbarui status secara atomik sesuai pemilik lease.

Record tidak boleh kedaluwarsa sebelum jendela retry klien habis. Purge terjadwal hanya menghapus record expired yang bukan `processing`. Efek database dan transisi claim berada dalam transaksi yang sama; panggilan eksternal memakai outbox/idempotency provider terpisah. `jobs` mempertahankan constraint idempotensi yang sudah ada untuk penerimaan job.

[Daftar bagian](README.md)
