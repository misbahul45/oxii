# FG-04 · Aturan bisnis

## BR-WSP-001

Jika keanggotaan dicabut, hentikan proses pada `unselected`. Jangan terbitkan `workspace.active.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-WSP-002

pembacaan berikutnya memakai ruang kerja yang dipilih. Jika slug tidak dikenal atau keanggotaan telah dicabut, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
