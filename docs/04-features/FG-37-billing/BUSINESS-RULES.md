# FG-37 · Aturan bisnis

## BR-BIL-001

Jika periode langganan tumpang tindih, hentikan proses pada `pending`. Jangan terbitkan `billing.calculated.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-BIL-002

aksi di atas kuota ditolak dengan informasi pemakaian dan pilihan paket. Jika meter periode atau hak paket tidak tersedia, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
