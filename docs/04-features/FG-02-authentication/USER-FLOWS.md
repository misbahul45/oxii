# FG-02 · USER-FLOWS

UF-AUT-001 · pemilik membuka `/authentication` untuk mendaftarkan email dan sandi. Sistem memeriksa akses publik tanpa data privat. Jika diterima, akun menunggu verifikasi email.

Jika batal, kembali ke anonymous. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (email sudah terdaftar), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-AUT-002 · meminta reset kata sandi

Pemilik meminta reset kata sandi. Respons generik tidak membedakan alamat terdaftar atau tidak. Tautan hanya dikirim ke alamat terverifikasi, token berlaku sekali dan kedaluwarsa, rate limit diterapkan, dan `Idempotency-Key` mencegah pengiriman ganda. Request/correlation ID mencatat percobaan.

## UF-AUT-005 · menonaktifkan akun secara aman

pemilik menggunakan `/authentication/menonaktifkan-akun-secara-aman` untuk menonaktifkan akun secara aman. Hasilnya **akun tidak dapat masuk dan tindakan serta masa retensi dicatat**. Jika akun masih menjadi pemilik tunggal workspace aktif, tidak ada perubahan parsial; sistem mengarahkan pemulihan sebelum percobaan baru. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.

## UF-AUT-004 · mengakhiri sesi akun

pemilik menggunakan `/authentication/mengakhiri-sesi-akun` untuk mengakhiri sesi akun. Hasilnya **sesi terpilih dicabut dan permintaan terlindungi berikutnya ditolak**. Jika sesi sudah dicabut atau bukan milik aktor, tidak ada perubahan parsial; sistem mengarahkan pemulihan sebelum percobaan baru. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.

## UF-AUT-003 · memverifikasi alamat email

Pemilik menggunakan rute usulan `/auth/email/verify` untuk memverifikasi alamat email. Token cocok, sekali pakai dan belum kedaluwarsa mengaktifkan akun. Token salah, kedaluwarsa atau terpakai ditolak.

## UF-AUT-006 · masuk dengan email dan sandi

Halaman `/login` memanggil API yang sudah ada `POST /api/v1/auth/login`. Backend memverifikasi email dan sandi, memastikan user dan tenant aktif, mengembalikan token sesi dan user publik, lalu mencatat audit `auth.login`. Web memvalidasi respons upstream dan menetapkan cookie sesi bertanda tangan. Kredensial salah atau user/tenant tidak aktif menghasilkan respons generik tanpa token. Bukti ini berasal dari kode baseline; alur baru belum memiliki hasil uji khusus pada sesi dokumentasi ini.
