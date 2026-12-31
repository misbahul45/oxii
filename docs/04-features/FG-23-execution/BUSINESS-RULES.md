# FG-23 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-EXE-001

Jika persetujuan kedaluwarsa, hentikan proses pada `queued`. Jangan terbitkan `execution.completed.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-EXE-002

langkah gagal dilanjutkan tanpa mengulang langkah yang sudah selesai. Jika lease dimiliki worker lain atau batas percobaan tercapai, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
