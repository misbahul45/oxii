# FG-22 · Aturan bisnis

## BR-APR-001

Jika versi berubah saat ditinjau, hentikan proses pada `pending`. Jangan terbitkan `approval.approved.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-APR-002

usulan kembali ke status revisi dengan alasan dan versi sumber. Jika aktor bukan penyetuju atau usulan kedaluwarsa, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
