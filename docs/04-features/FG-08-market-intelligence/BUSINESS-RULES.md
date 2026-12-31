# FG-08 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-MKT-001

Jika sumber tidak diberikan, hentikan proses pada `draft`. Jangan terbitkan `market_intelligence.recorded.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-MKT-002

perbandingan menunjukkan produk, harga, sumber, dan waktu observasi. Jika produk pembanding atau sumber tidak dapat diverifikasi, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
