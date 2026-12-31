# FG-20 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-SIG-001

Jika periode pembanding kosong, hentikan proses pada `detected`. Jangan terbitkan `proactive_intelligence.reviewed.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-SIG-002

status, alasan, aktor, dan waktu tinjau tercatat. Jika sinyal sudah ditutup atau versi bukti berubah, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
