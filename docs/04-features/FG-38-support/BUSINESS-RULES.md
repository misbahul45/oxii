# FG-38 · Aturan bisnis

USER membuka tiket sendiri. ADMIN membalas melalui akses terbatas.

## BR-SUP-001

Jika lampiran mengandung rahasia, hentikan proses pada `new`. Jangan terbitkan `support.open.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-SUP-002

tiket menyimpan ringkasan tersunting tanpa kredensial atau token. Jika rahasia masih ada di lampiran atau isi tiket, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.

- BR-TKT-001 · Hanya pembuka tiket dapat membaca balasan dan lampiran telah disaring
