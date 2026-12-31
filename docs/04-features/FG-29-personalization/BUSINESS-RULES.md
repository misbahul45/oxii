# FG-29 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-PER-001

Jika kartu tidak diizinkan, hentikan proses pada `default`. Jangan terbitkan `personalization.customized.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-PER-002

urutan kartu dan kepadatan informasi kembali ke nilai awal tanpa mengubah data usaha. Jika kunci preferensi tidak dikenal atau skema profil berubah, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
