# FG-15 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-PUR-001

Jika kuantitas bernilai nol, hentikan proses pada `draft`. Jangan terbitkan `procurement.ordered.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-PUR-002

jumlah diterima dan sisa pesanan pembelian tercatat terpisah. Jika jumlah diterima melebihi jumlah pesanan, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
