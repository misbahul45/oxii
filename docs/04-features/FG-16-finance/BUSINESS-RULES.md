# FG-16 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-FIN-001

Jika referensi transaksi telah dibukukan, hentikan proses pada `draft`. Jangan terbitkan `finance.posted.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-FIN-002

akun, nilai, mata uang, tanggal efektif, dan kategori tercatat di ledger. Jika nilai tidak positif atau mata uang tidak didukung, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
