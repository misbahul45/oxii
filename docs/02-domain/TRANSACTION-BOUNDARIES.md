# Batas transaksi

| Use case | Operasi dalam transaksi DB | Setelah commit |
|---|---|---|
| Konfirmasi order | validasi tenant, harga snapshot, cek/reservasi stok, tulis order dan idempotency result | terbitkan event outbox untuk analytics/notifikasi |
| Terima barang | validasi purchase order dan kuantitas; tulis receipt dan mutasi stok | perbarui proyeksi dan jadwalkan rekonsiliasi bila dibutuhkan |
| Posting transaksi keuangan | cek referensi unik; tulis posting sekali | publish event untuk ringkasan |
| Persetujuan proposal | cek status, role, versi, hash dan masa berlaku; simpan keputusan | enqueue job setelah transaksi commit |
| Klaim job | cek status dan lease; simpan owner, token lease, dan attempt | eksekusi di luar transaksi panjang |
| Hasil job | validasi owner/lease dan idempotency; simpan hasil atau unknown | publish event outcome |

Jangan menahan lock database saat memanggil LLM atau provider luar. Saat respons provider tidak pasti, simpan keadaan `unknown` dan periksa provider melalui reference/idempotency sebelum retry.

## Aturan konkurensi

- Kunci baris saldo secara konsisten agar dua reservasi tidak menghabiskan unit terakhir bersamaan.
- Pilih satu urutan penguncian untuk beberapa produk dan urutkan ID sebelum lock.
- Gunakan unique constraint sebagai pagar terakhir untuk idempotency dan natural key.
- Retry hanya transaksi lokal yang diketahui gagal karena konflik sementara. Jangan otomatis mengulang efek eksternal.

[Daftar bagian](README.md)
