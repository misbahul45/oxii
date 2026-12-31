# FG-10 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-SAL-001

Jika stok hanya satu unit, hentikan proses pada `draft`. Jangan terbitkan `sales.confirmed.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-SAL-002

pesanan dibatalkan dan reservasi stok dilepas satu kali. Jika pesanan sudah dipenuhi atau dibatalkan, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.

## BR-SAL-005

status pemenuhan dan bukti pengiriman terhubung ke pesanan dan tenant yang sama. Jika pesanan belum dibayar sesuai syarat atau sudah selesai, operasi ditolak sebelum commit dan data sebelumnya tetap utuh.

## BR-SAL-004

retur merujuk barang yang dipenuhi dan refund tidak melebihi pembayaran tertangkap. Jika barang belum dipenuhi atau refund melebihi nilai yang dibayar, operasi ditolak sebelum commit dan data sebelumnya tetap utuh.

## BR-SAL-003

pembayaran, mata uang, waktu, dan status terhubung ke pesanan yang benar. Jika jumlah atau mata uang tidak cocok dengan saldo pesanan, operasi ditolak sebelum commit dan data sebelumnya tetap utuh.
