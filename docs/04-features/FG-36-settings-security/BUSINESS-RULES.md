# FG-36 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-SEC-001

Jika tujuan pemrosesan tidak dikenal, hentikan proses pada `granted`. Jangan terbitkan `settings_security.revoked.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-SEC-002

pemrosesan opsional berikutnya berhenti dan status persetujuan terbaru tercatat. Jika peminta bukan pemilik data yang berwenang, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
