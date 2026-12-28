# INDEX-STRATEGY

## Prinsip

Indeks tenant dimulai dengan `tenant_id`, lalu kolom equality/join yang umum. Urutan selanjutnya mengikuti filter, sort dan keyset pagination yang dibuktikan query nyata. Constraint unik sekaligus menghasilkan indeks unik yang cukup untuk lookup prefix-nya. Jangan membuat indeks hanya karena sebuah FK; PostgreSQL tidak otomatis mengindeks sisi referencing dan kebutuhan baca harus diperiksa.

| Indeks aktif | Tujuan |
|---|---|
| `uq_products_sku(tenant_id,sku)` | Lookup SKU serta jaminan unik tenant |
| `uq_customers_code(tenant_id,code)` | Lookup kode pelanggan serta jaminan unik tenant |
| `uq_orders_reference(tenant_id,reference)` | Lookup referensi order dan deduplikasi |
| `ix_orders_customer_id(tenant_id,customer_id)` | Riwayat order per pelanggan |
| `ix_order_items_product_id(tenant_id,product_id)` | Cari item order per produk |
| `uq_stock_balances_product_id(tenant_id,product_id)` | Satu saldo tenant/produk dan update reservasi atomik |
| `ix_stock_moves_product_id(tenant_id,product_id)` | Riwayat mutasi produk |
| `ix_payments_order_id(tenant_id,order_id)` | Pembayaran per order |
| `ix_purchase_orders_supplier_id(tenant_id,supplier_id)` | Pembelian per pemasok |
| `ix_purchase_order_items_product_id(tenant_id,product_id)` | Item pembelian per produk |
| `ix_financial_transactions_account_id(tenant_id,account_id)` | Mutasi per akun |

Indeks nyata dan constraint unik tercatat pada [registri](../registry/database-indexes.json). Hindari index JSONB/vector sampai filter dan volume query terbukti. Gunakan indeks parsial untuk status aktif hanya bila selektivitas dan pola update sudah diukur.

## Bukti lokal terbatas

Empat query baca dieksekusi dalam koneksi PostgreSQL development dengan transaksi `default_transaction_read_only=on` dan input UUID sintetis. `EXPLAIN (ANALYZE, BUFFERS)` memilih indeks SKU, order-customer, saldo, serta payment-order. Planner menambahkan sort untuk dua urutan `created_at`; tabel lokal sangat kecil dan query tidak mengembalikan baris, jadi hasil ini hanya bukti wiring indeks, bukan benchmark atau proyeksi beban. Jangan menambah composite index tanpa cardinality, frekuensi query, dan biaya tulis dari data representatif.

[Daftar bagian](README.md)
