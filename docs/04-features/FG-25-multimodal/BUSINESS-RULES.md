# FG-25 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-MED-001

Jika isi berkas berbeda dari tipe deklarasi, hentikan proses pada `received`. Jangan terbitkan `multimodal.previewed.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-MED-002

koreksi tampil pada pratinjau sebelum disimpan. Jika berkas tidak terbaca atau keyakinan di bawah ambang, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
