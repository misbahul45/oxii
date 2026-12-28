# QUERY-CATALOG

Query aplikasi pada tabel tenant harus memuat `tenant_id` dari konteks otorisasi. Jangan menerima tenant dari filter UI sebagai bukti akses. Gunakan keyset pagination `(created_at, id)` untuk daftar panjang; batasi page size.

| Kebutuhan | Pola query | Akses yang diharapkan |
|---|---|---|
| Cari SKU | `products WHERE tenant_id=:t AND sku=:sku` | Unique `uq_products_sku(tenant_id,sku)` |
| Harga pada waktu order | `product_prices WHERE tenant_id=:t AND product_id=:p AND effective_at<=:at ORDER BY effective_at DESC LIMIT 1` | Unique `uq_product_prices_product_id` dapat melayani prefix equality dan waktu |
| Daftar order pelanggan | `orders WHERE tenant_id=:t AND customer_id=:c ORDER BY created_at DESC` | `ix_orders_customer_id`; saat ini memerlukan sort waktu |
| Item order | `order_items WHERE tenant_id=:t AND order_id=:o` | Unique `(tenant_id,order_id,product_id)` memberi prefix order |
| Baca saldo | `stock_balances WHERE tenant_id=:t AND product_id=:p` | Unique `uq_stock_balances_product_id` |
| Riwayat pembayaran | `payments WHERE tenant_id=:t AND order_id=:o ORDER BY created_at DESC` | `ix_payments_order_id`; saat ini memerlukan sort waktu |
| Riwayat mutasi stok | `stock_moves WHERE tenant_id=:t AND product_id=:p ORDER BY created_at DESC` | `ix_stock_moves_product_id`; tambahkan keyset setelah query dipakai |
| Transaksi akun | `financial_transactions WHERE tenant_id=:t AND account_id=:a ORDER BY created_at DESC` | `ix_financial_transactions_account_id` |
| Audit terbaru | `audit_logs WHERE tenant_id=:t ORDER BY created_at DESC, id DESC` | `ix_audit_logs_tenant_id_created_at` |
| Job tenant | `jobs WHERE tenant_id=:t AND status=:s ORDER BY created_at` | indeks tenant/status dan tenant/waktu yang ada |

Hindari `SELECT *`, offset besar, filter tenant setelah query, dan N+1 pada relasi. Hitung total hanya jika alur UI membutuhkannya. Query agregasi analitik harus menetapkan jendela waktu dan status sumber, lalu membandingkan rencana dengan volume representatif sebelum menambah indeks.

Snapshot `EXPLAIN (ANALYZE, BUFFERS)` lokal untuk empat pola di atas memakai ID tenant/objek sintetis tanpa hasil. PostgreSQL memilih `uq_products_sku`, `ix_orders_customer_id`, `uq_stock_balances_product_id`, dan `ix_payments_order_id`. Dua query urutan menambah sort kecil karena indeks belum mencakup waktu. Ini membuktikan kecocokan predicate dengan indeks pada DB lokal kecil, bukan performa produksi atau alasan otomatis untuk membuat indeks baru.

[Daftar bagian](README.md)
