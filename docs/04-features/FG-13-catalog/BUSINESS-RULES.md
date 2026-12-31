# FG-13 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-PRD-001

Jika SKU sudah digunakan, hentikan proses pada `new`. Jangan terbitkan `catalog.active.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-PRD-002

produk tidak tersedia untuk pesanan baru dan tetap ada di riwayat. Jika pesanan terbuka atau reservasi masih merujuk produk, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
