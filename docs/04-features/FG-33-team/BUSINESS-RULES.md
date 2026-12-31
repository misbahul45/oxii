# FG-33 · Aturan bisnis

Pensiun. Simpan audit lama. Tutup undangan, keanggotaan dan pengalihan peran.

## Arsip sebelum migrasi dan referensi ID

## BR-TEM-001

Jika penerima sudah menjadi anggota, hentikan proses pada `draft`. Jangan terbitkan `team.invited.v1`.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-TEM-002

akses anggota berhenti dan pekerjaan aktif dialihkan dengan jejak audit. Jika anggota pemilik tunggal atau pekerjaan penting belum dialihkan, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.
