# FG-39 · Aturan bisnis

ADMIN mengelola platform dengan audit. Isi bisnis memerlukan akses dukungan terbatas.

## BR-ADM-001

Jika persetujuan pemilik tidak ada, hentikan proses pada `requested`. Jangan terbitkan `administration.reviewed.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-ADM-002

akses berakhir dan setiap penggunaan dapat diaudit. Jika grant tidak cocok dengan permintaan atau sesi operator masih aktif, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.

- BR-ACC-001 · Suspensi mencabut sesi dan pemulihan tercatat tanpa akses isi bisnis

- BR-ADJ-001 · Perubahan menyimpan alasan, nilai sebelum dan sesudah serta pelaku
