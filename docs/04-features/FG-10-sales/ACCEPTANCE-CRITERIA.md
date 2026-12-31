# FG-10 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-SAL-001 · D2 · pesanan menyimpan harga saat konfirmasi dan reservasi dua unit
- TASK-SAL-002 · D2 · pesanan dibatalkan dan reservasi stok dilepas satu kali
- TASK-SAL-003 · D2 · pembayaran, mata uang, waktu, dan status terhubung ke pesanan yang benar
- TASK-SAL-004 · D2 · retur merujuk barang yang dipenuhi dan refund tidak melebihi pembayaran tertangkap
- TASK-SAL-005 · D2 · status pemenuhan dan bukti pengiriman terhubung ke pesanan dan tenant yang sama

## Alur utama

- **REQ-SAL-001** · USER dapat mengonfirmasi dua unit produk dalam pesanan; sistem menghasilkan **pesanan menyimpan harga saat konfirmasi dan reservasi dua unit** dalam bisnis sendiri pada versi yang diperiksa.
- Kasir dapat membuat draft dengan customer dan item yang tervalidasi. Konfirmasi menyimpan satu pesanan dan item terkait hanya setelah pemeriksaan stok; penolakan tidak meninggalkan pesanan atau reservasi parsial.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: stok hanya satu unit.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-SAL-002 · membatalkan pesanan sebelum pemenuhan

- USER dapat membatalkan pesanan sebelum pemenuhan; hasil baca ulang adalah **pesanan dibatalkan dan reservasi stok dilepas satu kali**.
- Jika pesanan sudah dipenuhi atau dibatalkan, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.

## REQ-SAL-005 · mencatat pemenuhan dan pengiriman pesanan

- USER dapat mencatat pemenuhan dan pengiriman pesanan; pembacaan ulang membuktikan **status pemenuhan dan bukti pengiriman terhubung ke pesanan dan tenant yang sama**.
- Jika pesanan belum dibayar sesuai syarat atau sudah selesai, kondisi sebelum operasi tetap utuh.
- `Idempotency-Key` mencegah efek ganda; request/correlation ID membedakan percobaan.

## REQ-SAL-004 · mencatat retur dan pengembalian dana

- USER dapat mencatat retur dan pengembalian dana; pembacaan ulang membuktikan **retur merujuk barang yang dipenuhi dan refund tidak melebihi pembayaran tertangkap**.
- Jika barang belum dipenuhi atau refund melebihi nilai yang dibayar, kondisi sebelum operasi tetap utuh.
- `Idempotency-Key` mencegah efek ganda; request/correlation ID membedakan percobaan.

## REQ-SAL-003 · mencatat pembayaran pesanan

- USER dapat mencatat pembayaran pesanan; pembacaan ulang membuktikan **pembayaran, mata uang, waktu, dan status terhubung ke pesanan yang benar**.
- Jika jumlah atau mata uang tidak cocok dengan saldo pesanan, kondisi sebelum operasi tetap utuh.
- `Idempotency-Key` mencegah efek ganda; request/correlation ID membedakan percobaan.
