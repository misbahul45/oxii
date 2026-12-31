# FG-35 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-NTF-001

Jika pemberitahuan milik akun lain, hentikan proses pada `unread`. Jangan terbitkan `notifications.read.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-NTF-002

hanya kategori terpilih yang dikirim dan preferensi tersimpan per pengguna. Jika kategori tidak dikenal atau kanal tidak tersedia, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
