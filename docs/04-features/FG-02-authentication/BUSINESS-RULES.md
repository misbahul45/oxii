# FG-02 · Aturan bisnis

## BR-AUT-001

Jika email sudah terdaftar, hentikan proses pada `anonymous`. Jangan terbitkan `authentication.pending_verification.v1`.

## BR-AUT-006

Login menerbitkan token dan mencatat audit hanya jika kredensial benar serta user dan tenant berstatus aktif. Kegagalan memakai respons kredensial generik tanpa token dan tanpa pengungkapan apakah akun terdaftar.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

## BR-AUT-002

tautan sekali pakai dikirim ke alamat terverifikasi tanpa mengungkap apakah akun terdaftar. Jika alamat belum terverifikasi atau batas permintaan tercapai, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.

## BR-AUT-005

akun tidak dapat masuk dan tindakan serta masa retensi dicatat. Jika akun masih menjadi pemilik tunggal workspace aktif, operasi ditolak sebelum commit dan data sebelumnya tetap utuh.

## BR-AUT-004

sesi terpilih dicabut dan permintaan terlindungi berikutnya ditolak. Jika sesi sudah dicabut atau bukan milik aktor, operasi ditolak sebelum commit dan data sebelumnya tetap utuh.

## BR-AUT-003

akun aktif setelah token sekali pakai yang cocok digunakan. Jika token kedaluwarsa, sudah dipakai, atau tidak cocok, operasi ditolak sebelum commit dan data sebelumnya tetap utuh.
