# FG-02 · USER-FLOWS

Pendaftaran publik selalu USER. ADMIN diprovisikan secara internal.

## UF-AUT-001 · mendaftarkan email dan sandi

Pemilik membuka `/authentication` untuk mendaftarkan email dan sandi. Halaman memvalidasi sandi minimal 12 karakter di sisi klien sebelum satu request pun dikirim. Rute BFF `POST /bff/auth/register` memeriksa asal yang sama, meneruskan `Idempotency-Key` UUID, dan memanggil `POST /api/v1/authentication/requests`. Jika diterima, API membuat tenant dan user dengan status `pending_verification`, menjadwalkan tautan verifikasi, dan menjawab 202 dengan `pending_verification`.

Jika batal, kembali ke anonymous. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Email yang sudah terdaftar tetap dijawab 202 dengan status yang sama dan audit `auth.registration_rejected` sehingga respons tidak membuka keberadaan akun; tidak ada akun kedua. Rate limit registrasi 10 permintaan per jam per IP menghasilkan 429.

## UF-AUT-002 · meminta reset kata sandi

Pemilik membuka `/authentication/lupa-kata-sandi` dan meminta reset kata sandi lewat `POST /bff/auth/password/reset` menuju `POST /api/v1/auth/password/reset`. Respons generik `reset_requested` tidak membedakan alamat terdaftar atau tidak. Tautan hanya dibuat untuk akun aktif yang sudah terverifikasi, token berlaku satu jam dan sekali pakai, rate limit 5 permintaan per jam per email, dan `Idempotency-Key` mencegah pengiriman ganda. Request/correlation ID mencatat percobaan.

## UF-AUT-003 · memverifikasi alamat email

Pemilik membuka tautan `/auth/email/verify#token=...`. Halaman memindahkan token dari fragment URL ke memori sebelum render, sehingga token tidak tersisa di address bar atau HTML. Tombol verifikasi memanggil `POST /bff/auth/email/verify` menuju `POST /api/v1/auth/email/verify`. Token cocok, sekali pakai dan belum kedaluwarsa (24 jam) mengaktifkan user dan tenant. Token salah, kedaluwarsa atau terpakai ditolak dengan kode `INVALID_AUTH_TOKEN`.

## UF-AUT-004 · mengakhiri sesi akun

Pemilik melihat daftar sesinya di `GET /api/v1/auth/sessions` dan mengakhiri satu sesi lewat `POST /api/v1/auth/sessions/revoke` dengan `session_id` target. Hasilnya **sesi terpilih dicabut dan permintaan terlindungi berikutnya ditolak**, karena `resolve_identity` memeriksa baris sesi yang masih hidup pada setiap permintaan. Jika sesi sudah dicabut atau bukan milik aktor, API menolak dengan `SESSION_UNAVAILABLE` atau 403; tidak ada perubahan parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda. Rute terlindungi `POST /api/v1/auth/logout` mencabut sesi pemanggil dengan alasan `logout`.

## UF-AUT-005 · menonaktifkan akun secara aman

Pemilik memakai halaman `/account/security` untuk menonaktifkan akun lewat `POST /bff/auth/account/deactivate` menuju `POST /api/v1/auth/account/deactivate`. Hasilnya **akun tidak dapat masuk dan tindakan serta masa retensi dicatat**: status user menjadi `deactivated`, semua sesi dan token verifikasi/reset yang masih terbuka dicabut, dan retensi default 30 hari (`auth_deactivation_retention_days`) dicatat pada audit `auth.account_deactivated`. Jika konfirmasi penonaktifan kedaluwarsa, API menolak dengan 409 `ACCOUNT_OWNERSHIP_CONFLICT`; tidak ada perubahan parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.

## UF-AUT-006 · masuk dengan email dan sandi

Halaman `/login` memanggil `POST /bff/auth/login`, yang meneruskan ke `POST /api/v1/auth/login`. Backend memverifikasi email dan sandi, memastikan user dan tenant aktif, menulis baris sesi `auth_sessions`, mengembalikan token sesi dan user publik, lalu mencatat audit `auth.login`. Permutasi user tidak ada, user nonaktif, tenant nonaktif, dan sandi salah semuanya menghasilkan 401 `INVALID_CREDENTIALS`; kasus user tidak ada tetap memverifikasi hash dummy agar waktu respons seragam. Web memvalidasi respons upstream dan menetapkan cookie sesi bertanda tangan. Konfirmasi kata sandi baru juga mencabut semua sesi dengan alasan `password_reset`.

Bukti eksekusi: [TEST-PLAN.md](TEST-PLAN.md) mencatat apa yang sudah dijalankan dan apa yang belum.

- UF-IDN-001 · USER · `/business/identity` · Registrasi USER dan migrasi peran

- UF-SES-001 · USER · `/business/sessions` · Migrasi sesi dan seed dua akun
