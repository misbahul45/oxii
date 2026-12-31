# FG-21 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-ACT-001

Jika harga usulan negatif, hentikan proses pada `draft`. Jangan terbitkan `action_center.proposed.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-ACT-002

usulan dibatalkan dan tidak dapat masuk antrean eksekusi. Jika usulan sudah disetujui atau dijalankan, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
