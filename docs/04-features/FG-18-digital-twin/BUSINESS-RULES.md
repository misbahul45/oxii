# FG-18 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-TWN-001

Jika metrik berasal dari periode berbeda, hentikan proses pada `collecting`. Jangan terbitkan `digital_twin.frozen.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-TWN-002

selisih metrik memakai versi sumber dan waktu potong yang tercatat. Jika snapshot berasal dari tenant atau definisi metrik berbeda, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
