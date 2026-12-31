# FG-10 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-SAL-001 · USER membuka `/sales`, memilih customer dan item, lalu membuat draft pesanan. Kasir mengonfirmasi draft setelah memeriksa produk dan kuantitas. Sistem memeriksa identitas aktif, izin sales:use, tenant, dan stok yang tersedia. Jika diterima, sistem menyimpan pesanan beserta item dan harga satuan yang dibaca saat konfirmasi, lalu meminta FG-14 mencatat receipt reservasi untuk dua unit. Draft atau konfirmasi yang ditolak tidak membuat pesanan parsial atau reservasi.

Jika batal, kembali ke draft. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (stok hanya satu unit), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-SAL-002 · membatalkan pesanan sebelum pemenuhan

Kasir hanya membatalkan pesanan yang belum fulfilled. Sales memiliki transisi status pesanan dan meminta Inventory melepas reservasi melalui receipt yang terikat reservation ID. Sales tidak mengubah saldo stok langsung. Pembatalan serta pelepasan dicatat sekali dan dapat diulang secara idempoten.

## UF-SAL-005 · mencatat pemenuhan dan pengiriman pesanan

USER menggunakan `/sales/mencatat-pemenuhan-dan-pengiriman` untuk mencatat pemenuhan dan pengiriman pesanan. Hasilnya **status pemenuhan dan bukti pengiriman terhubung ke pesanan dan tenant yang sama**. Jika pesanan belum dibayar sesuai syarat atau sudah selesai, tidak ada perubahan parsial; sistem mengarahkan pemulihan sebelum percobaan baru. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.

## UF-SAL-004 · mencatat retur dan pengembalian dana

USER menggunakan `/sales/mencatat-retur-dan-pengembalian-da` untuk mencatat retur dan pengembalian dana. Hasilnya **retur merujuk barang yang dipenuhi dan refund tidak melebihi pembayaran tertangkap**. Jika barang belum dipenuhi atau refund melebihi nilai yang dibayar, tidak ada perubahan parsial; sistem mengarahkan pemulihan sebelum percobaan baru. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.

## UF-SAL-003 · mencatat pembayaran pesanan

USER menggunakan `/sales/mencatat-pembayaran-pesanan` untuk mencatat pembayaran pesanan. Hasilnya **pembayaran, mata uang, waktu, dan status terhubung ke pesanan yang benar**. Jika jumlah atau mata uang tidak cocok dengan saldo pesanan, tidak ada perubahan parsial; sistem mengarahkan pemulihan sebelum percobaan baru. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
