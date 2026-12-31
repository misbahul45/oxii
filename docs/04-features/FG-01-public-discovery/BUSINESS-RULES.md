# FG-01 · Aturan bisnis

Pengunjung melihat harga per bisnis. Pendaftaran selalu menghasilkan USER.

## BR-PUB-001

Jika tautan tujuan tidak tersedia, hentikan proses pada `public`. Jangan terbitkan `public_discovery.published.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-PUB-002

tautan panduan dan privasi tampil tanpa sesi. Jika tautan bantuan publik tidak tersedia, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
