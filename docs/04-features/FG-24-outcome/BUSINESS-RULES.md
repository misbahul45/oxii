# FG-24 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-OUT-001

Jika jendela pengukuran belum selesai, hentikan proses pada `waiting`. Jangan terbitkan `outcome.evaluated.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-OUT-002

umpan balik terhubung ke jendela ukur, hasil, dan tindakan asal. Jika jendela ukur masih terbuka atau hasil belum diverifikasi, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
