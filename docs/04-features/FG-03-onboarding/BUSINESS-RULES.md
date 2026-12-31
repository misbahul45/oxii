# FG-03 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-ONB-001

Jika target omzet negatif, hentikan proses pada `draft`. Jangan terbitkan `onboarding.confirmed.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-ONB-002

nama, kategori, lokasi, dan target usaha tersimpan sebagai draf onboarding. Jika lokasi wajib kosong atau target tidak valid, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
