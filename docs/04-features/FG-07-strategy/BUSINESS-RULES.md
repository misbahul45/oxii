# FG-07 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-STR-001

Jika tenggat sudah lewat, hentikan proses pada `draft`. Jangan terbitkan `strategy.planned.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-STR-002

kemajuan dihitung dari baseline, target, dan periode yang disepakati. Jika baseline atau periode ukur tidak tersedia, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
