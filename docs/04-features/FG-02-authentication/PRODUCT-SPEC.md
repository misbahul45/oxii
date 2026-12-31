# FG-02 · Spesifikasi produk

Pendaftaran publik selalu USER. ADMIN diprovisikan secara internal.

- TASK-AUT-001 · D1 · akun menunggu verifikasi email
- TASK-AUT-002 · D1 · tautan sekali pakai dikirim ke alamat terverifikasi tanpa mengungkap apakah akun terdaftar
- TASK-AUT-003 · D1 · akun aktif setelah token sekali pakai yang cocok digunakan
- TASK-AUT-004 · D1 · sesi terpilih dicabut dan permintaan terlindungi berikutnya ditolak
- TASK-AUT-005 · D1 · akun tidak dapat masuk dan tindakan serta masa retensi dicatat
- TASK-AUT-006 · D1 · sesi web aktif untuk pengguna dan tenant yang sama dan audit login tercatat
- TASK-IDN-001 · D1 · ADMIN hanya melalui provisioning internal, anggota lama tanpa kepemilikan dikarantina
- TASK-SES-001 · D1 · Token lama ditolak dan seed berulang tidak membuat bisnis tambahan

## Masalah dan hasil

USER perlu mendaftarkan email dan sandi. Hasil yang harus diamati adalah **akun menunggu verifikasi email**. Fitur bekerja pada tenant aktif dan menyatakan bila data tidak cukup atau berubah.

## Alur dan batas

Alur utama [UF-AUT-001](USER-FLOWS.md), aturan [BR-AUT-001](BUSINESS-RULES.md), dan kebutuhan [REQ-AUT-001](../../registry/requirements.json). Sistem tidak menampilkan sukses sebelum efek diverifikasi dari sumber otoritatif. Layanan verifikasi membaca ulang status user setelah commit dan menolak dengan 500 bila status `active` belum terbaca ([apps/api/oxii/modules/auth/verification.py](../../../apps/api/oxii/modules/auth/verification.py)).

## Cakupan

- Menjalankan mendaftarkan email dan sandi dengan validasi input, ownership, dan izin.
- Menjelaskan kegagalan **email sudah terdaftar** serta pemulihan yang tidak menggandakan operasi.
- Mencatat bukti perubahan dan korelasi yang diperlukan untuk audit.

Integrasi eksternal, eksekusi otomatis, keputusan AI, atau perubahan kebijakan memerlukan kontrak khusus.

## Status implementasi pada branch task

Perubahan berikut ada pada working tree `feat/fg02-task-aut-001-authentication` dan belum di-commit.

- Registrasi: `POST /api/v1/authentication/requests` membuat tenant dan user dengan status `pending_verification`, menerbitkan token verifikasi satu kali pakai, dan menjadwalkan pengiriman tautan ([apps/api/oxii/api/authentication_router.py](../../../apps/api/oxii/api/authentication_router.py)).
- Verifikasi, reset kata sandi, pencabutan sesi, dan penonaktifan akun tersedia di [apps/api/oxii/api/auth_router.py](../../../apps/api/oxii/api/auth_router.py).
- Halaman web `/authentication`, `/authentication/lupa-kata-sandi`, `/auth/email/verify`, dan `/auth/password/reset` memakai rute BFF yang sama-asal dengan kunci idempotensi UUID.

Kedua bagian itu tetap menunggu commit, sinkronisasi OpenAPI, dan review Project Manager sebelum status berubah dari draft.

## Alur login pada baseline

Rute `/login` dan `POST /api/v1/auth/login` sudah ada pada repository. Alur [UF-AUT-006](USER-FLOWS.md) menambah spesifikasi terhadap perilaku kode tersebut. Pada baseline, login kini menulis baris sesi ke tabel `auth_sessions`, sehingga pencabutan sesi menolak permintaan berikutnya. Kontrak event login tetap usulan karena baseline menulis audit `auth.login`, bukan event `auth.login_recorded.v1`. Status alur yang sudah ada tidak menyatakan verifikasi runtime baru.
