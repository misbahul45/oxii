# FG-02 · Aturan bisnis

Pendaftaran publik selalu USER. ADMIN diprovisikan secara internal.

## BR-AUT-001

Jika email sudah terdaftar, hentikan proses pada `anonymous`. Jangan terbitkan `authentication.pending_verification.v1`.

Implementasi pada branch task mengikuti aturan ini dengan respons 202 generik yang sama untuk alamat terdaftar dan tidak terdaftar, sehingga tidak membuka keberadaan akun. Tidak ada event yang diterbitkan; audit `auth.registration_rejected` dengan alasan `email_already_registered` dicatat pada tenant milik akun lama.

## BR-AUT-006

Login menerbitkan token dan mencatat audit hanya jika kredensial benar serta user dan tenant berstatus aktif. Kegagalan memakai respons kredensial generik tanpa token dan tanpa pengungkapan apakah akun terdaftar.

Implementasi login memverifikasi hash dummy untuk email yang tidak terdaftar agar waktu respons tidak membedakan kasus. Audit `auth.login` hanya ditulis pada jalur sukses.

## Invarian

1. Pembacaan/perubahan dibatasi pada tenant aktif dan izin diperiksa saat operasi dilakukan.
2. Kegagalan validasi tidak menimbulkan perubahan parsial atau event sukses.
3. Retry dengan idempotency key sama tidak menggandakan efek; konflik versi meminta pembacaan ulang.
4. Audit mencatat aktor, tenant, objek, waktu, hasil, dan korelasi tanpa payload sensitif yang tidak diperlukan.

Implementasi invarian pada branch task: `IdempotencyGuard` menyimpan satu baris per kunci di `auth_idempotency_records`. Replay kunci sama mengembalikan hasil tercatat. Kunci sama dengan isi berbeda (hash permintaan HMAC berbeda) menolak dengan 409 `IDEMPOTENCY_CONFLICT`. Audit tidak menyimpan kata sandi atau token mentah; token disimpan hanya sebagai SHA-256.

## BR-AUT-002

tautan sekali pakai dikirim ke alamat terverifikasi tanpa mengungkap apakah akun terdaftar. Jika alamat belum terverifikasi atau batas permintaan tercapai, operasi ditolak sebelum commit dan state sebelumnya tetap utuh.

Implementasi reset hanya membuat token untuk akun berstatus `active` dengan `email_verified_at` terisi. Permintaan di luar itu dicatat sebagai replay idempoten tanpa pengiriman, dan respons tetap `reset_requested`.

## BR-AUT-005

akun tidak dapat masuk dan tindakan serta masa retensi dicatat. Jika konfirmasi penonaktifan kedaluwarsa, operasi ditolak sebelum commit dan data sebelumnya tetap utuh.

Implementasi mengunci baris user, menghitung pemilik aktif, lalu menolak dengan 409 `ACCOUNT_OWNERSHIP_CONFLICT` bila pemilik aktif tinggal satu. Penonaktifan mencabut semua sesi serta token verifikasi dan reset yang terbuka, lalu mencatat retensi 30 hari pada audit.

## BR-AUT-004

sesi terpilih dicabut dan permintaan terlindungi berikutnya ditolak. Jika sesi sudah dicabut atau bukan milik aktor, operasi ditolak sebelum commit dan data sebelumnya tetap utuh.

Implementasi memverifikasi kepemilikan sesi lewat `user_id` pada baris `auth_sessions` yang dikunci `FOR UPDATE`, dan `resolve_identity` menolak permintaan berikutnya karena baris sesi tidak lagi hidup.

## BR-AUT-003

akun aktif setelah token sekali pakai yang cocok digunakan. Jika token kedaluwarsa, sudah dipakai, atau tidak cocok, operasi ditolak sebelum commit dan data sebelumnya tetap utuh.

Implementasi mencari token hanya berdasarkan hash SHA-256 dan purpose, mengonsumsinya di dalam transaksi yang sama dengan aktivasi user dan tenant, lalu membaca ulang status setelah commit.

- BR-IDN-001 · ADMIN hanya melalui provisioning internal, anggota lama tanpa kepemilikan dikarantina

- BR-SES-001 · Token lama ditolak dan seed berulang tidak membuat bisnis tambahan
