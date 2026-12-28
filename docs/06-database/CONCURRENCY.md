# CONCURRENCY

Fondasi saldo memakai satu baris `stock_balances` per tenant dan produk. Untuk reservasi `q`, transaksi menjalankan pembaruan bersyarat atomik:

```sql
UPDATE stock_balances
SET reserved = reserved + :q
WHERE tenant_id = :tenant_id
  AND product_id = :product_id
  AND quantity - reserved >= :q;
```

Satu baris terpengaruh berarti reservasi memperoleh unit. Nol baris berarti saldo tidak cukup atau produk tidak terlihat. PostgreSQL mengunci baris selama update; pada `READ COMMITTED`, kondisi dievaluasi kembali setelah transaksi pesaing melepas kunci. CHECK `quantity >= reserved AND reserved >= 0` menjadi pagar integritas tambahan. Transaksi aplikasi kelak harus menulis `stock_reservations` dan update saldo secara atomik.

Untuk reservasi banyak produk, kunci/perbarui berdasarkan urutan ID produk yang stabil. Bila deadlock atau serialization error terjadi, ulangi seluruh transaksi dengan jumlah percobaan terbatas dan jeda acak. Jangan ulangi hanya statement yang gagal di transaksi aborted. Batas unik tenant dan referensi menolak efek duplikat, tetapi klien tetap perlu idempotency key pada kontrak operasi.

Uji integrasi memakai dua koneksi PostgreSQL dan satu unit tersedia. Kedua update dimulai bersamaan. Hasil yang disyaratkan satu sukses dan satu konflik; saldo fisik tetap satu dan nilai reserved menjadi satu. Uji saat ini memverifikasi primitif DB, belum membuat layanan order atau tabel idempotensi.

Pola yang sama untuk koreksi stok, perpindahan, penerimaan pembelian, dan refund harus memakai operasi kondisional atau lock eksplisit serta audit append-only pada desain fitur terkait.

[Daftar bagian](README.md)
