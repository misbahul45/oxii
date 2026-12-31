# FG-12 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-CUS-001

Jika kode pelanggan telah dipakai, hentikan proses pada `new`. Jangan terbitkan `customers.active.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-CUS-002

kontak baru tersimpan dan perubahan sensitif diaudit. Jika kontak duplikat atau tidak valid, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
