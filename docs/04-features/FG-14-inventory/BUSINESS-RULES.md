# FG-14 · Aturan bisnis

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## BR-INV-001

Jika stok telah dicadangkan pesanan lain, hentikan proses pada `available`. Jangan terbitkan `inventory.reserved.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-INV-002

stok tersedia bertambah satu kali dan riwayat pergerakan tetap utuh. Jika reservasi telah dipenuhi atau sudah dilepas, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.

## BR-INV-004

selisih menghasilkan adjustment terlacak tanpa menghapus riwayat pergerakan. Jika hitung fisik belum disetujui atau saldo berubah sejak pembacaan, operasi ditolak sebelum commit dan data sebelumnya tetap utuh.

## BR-INV-003

mutasi keluar dan masuk seimbang dalam satu transaksi dan riwayat tetap utuh. Jika lokasi tujuan tidak aktif atau stok tersedia tidak cukup, operasi ditolak sebelum commit dan data sebelumnya tetap utuh.
