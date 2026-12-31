# FG-05 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-CMD-001

Jika periode terbalik, hentikan proses pada `idle`. Jangan terbitkan `command_center.visible.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-CMD-002

ringkasan menampilkan periode, zona waktu, dan sumber metrik yang dipilih. Jika rentang tanggal terbalik atau sumber data belum lengkap, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
