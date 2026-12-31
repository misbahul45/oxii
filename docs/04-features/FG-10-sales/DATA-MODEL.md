# FG-10 · DATA-MODEL

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## Entitas foundation yang tersedia

| Entitas | Pemilik | Status pada foundation | Penggunaan |
|---|---|---|---|
| `orders` | FG-10 Sales | `CREATE_NOW` | Kolom foundation: `tenant_id`, `customer_id`, `reference`, `status`, dan `created_at`. |
| `order_items` | FG-10 Sales | `CREATE_NOW` | Kolom foundation: `tenant_id`, `order_id`, `product_id`, `quantity`, `unit_price`, dan `created_at`. Subtotal dihitung dari kuantitas dan harga satuan, belum disimpan. |
| `payments` | FG-10 Sales | `CREATE_NOW` | Kolom foundation: `tenant_id`, `order_id`, `reference`, `amount`, dan `created_at`. Currency, kanal pembayaran, dan status pembayaran belum menjadi kolom. |
| `stock_reservations` | FG-14 Inventory | `CREATE_NOW` | Kolom foundation: `tenant_id`, `order_item_id`, `quantity`, `status`, dan `created_at`. Sales meminta perubahan lewat kontrak FG-14 dan tidak menulis saldo langsung. |

Foundation tidak menyimpan snapshot harga di `orders`, nilai total pesanan, subtotal item, currency per pembayaran, status pembayaran, atau jenis kanal seperti COD. Nilai tersebut perlu ditambahkan melalui kontrak dan migrasi yang ditinjau sebelum alur yang membutuhkannya dapat dinyatakan siap. `business_profiles.currency` saat ini dibatasi ke IDR, tetapi batas itu bukan bukti bahwa kolom currency tersedia pada setiap order atau payment.

## Entitas rancangan lanjutan

| Entitas | Status | Peran |
|---|---|---|
| `order_status_history` | `DESIGN_ONLY` | Riwayat transisi status pesanan. |
| `payment_allocations` | `DESIGN_ONLY` | Alokasi pembayaran ke saldo pesanan saat satu pembayaran mencakup lebih dari satu kewajiban. |
| `fulfillments` | `DESIGN_ONLY` | Pengiriman atau pemenuhan pesanan. |
| `fulfillment_items` | `DESIGN_ONLY` | Kuantitas item yang dipenuhi pada setiap fulfillment. |
| `returns` | `DESIGN_ONLY` | Proses retur yang terkait ke pesanan dan bukti pemenuhan. |
| `return_items` | `DESIGN_ONLY` | Item dan kuantitas yang dikembalikan. |
| `refunds` | `DESIGN_ONLY` | Pengembalian dana yang dibatasi oleh pembayaran tertangkap. |

Status tersebut merujuk [cakupan tabel](../../06-database/TABLE-COVERAGE.md), [kamus data](../../06-database/DATA-DICTIONARY.md), dan registri [database-tables](../../registry/database-tables.json). Status desain tidak membuktikan bahwa tabel tersedia secara fisik. Sebelum implementasi tiap alur, verifikasi tabel, revision, constraint, indeks, dan kontrak receipt terhadap migrasi yang berlaku.

Operasi membuat pesanan membaca dan menyimpan snapshot harga serta item dalam satu transaksi. Reservasi stok dikelola FG-14 memakai receipt yang mengikat `reservation_id`, `order_id`, produk, kuantitas, hasil, dan versi. Pembayaran mencatat COD sebagai kanal pembayaran pada UF-SAL-003, bukan sebagai alur pembuatan pesanan. Setiap mutasi memeriksa tenant, izin, versi, dan `Idempotency-Key` sebelum commit; kegagalan membatalkan perubahan lokal secara atomik.
