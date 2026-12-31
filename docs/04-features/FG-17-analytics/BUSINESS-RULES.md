# FG-17 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-ANA-001

Jika zona waktu usaha belum ditetapkan, hentikan proses pada `pending`. Jangan terbitkan `analytics.computed.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-ANA-002

perbandingan mencantumkan periode, zona waktu, sumber, dan perubahan nilai. Jika periode atau definisi KPI tidak dapat dibandingkan, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
