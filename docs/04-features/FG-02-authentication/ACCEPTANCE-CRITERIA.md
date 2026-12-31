# FG-02 · Kriteria penerimaan

Pendaftaran publik selalu USER. ADMIN diprovisikan secara internal.

- TASK-AUT-001 · D1 · akun menunggu verifikasi email
- TASK-AUT-002 · D1 · tautan sekali pakai dikirim ke alamat terverifikasi tanpa mengungkap apakah akun terdaftar
- TASK-AUT-003 · D1 · akun aktif setelah token sekali pakai yang cocok digunakan
- TASK-AUT-004 · D1 · sesi terpilih dicabut dan permintaan terlindungi berikutnya ditolak
- TASK-AUT-005 · D1 · akun tidak dapat masuk dan tindakan serta masa retensi dicatat
- TASK-AUT-006 · D1 · sesi web aktif untuk pengguna dan tenant yang sama dan audit login tercatat
- TASK-IDN-001 · D1 · ADMIN hanya melalui provisioning internal, anggota lama tanpa kepemilikan dikarantina
- TASK-SES-001 · D1 · Token lama ditolak dan seed berulang tidak membuat bisnis tambahan

## Alur utama

- **REQ-AUT-001** · USER dapat mendaftarkan email dan sandi; sistem menghasilkan **akun menunggu verifikasi email** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: email sudah terdaftar.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-AUT-002 · meminta reset kata sandi

- USER dapat meminta reset kata sandi; hasil baca ulang adalah **tautan sekali pakai dikirim ke alamat terverifikasi tanpa mengungkap apakah akun terdaftar**.
- Jika alamat belum terverifikasi atau batas permintaan tercapai, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.

## REQ-AUT-005 · menonaktifkan akun secara aman

- USER dapat menonaktifkan akun secara aman; pembacaan ulang membuktikan **akun tidak dapat masuk dan tindakan serta masa retensi dicatat**.
- Jika konfirmasi penonaktifan kedaluwarsa, kondisi sebelum operasi tetap utuh.
- `Idempotency-Key` mencegah efek ganda; request/correlation ID membedakan percobaan.

## REQ-AUT-004 · mengakhiri sesi akun

- USER dapat mengakhiri sesi akun; pembacaan ulang membuktikan **sesi terpilih dicabut dan permintaan terlindungi berikutnya ditolak**.
- Jika sesi sudah dicabut atau bukan milik aktor, kondisi sebelum operasi tetap utuh.
- `Idempotency-Key` mencegah efek ganda; request/correlation ID membedakan percobaan.

## REQ-AUT-003 · memverifikasi alamat email

- USER dapat memverifikasi alamat email; pembacaan ulang membuktikan **akun aktif setelah token sekali pakai yang cocok digunakan**.
- Jika token kedaluwarsa, sudah dipakai, atau tidak cocok, kondisi sebelum operasi tetap utuh.
- `Idempotency-Key` mencegah efek ganda; request/correlation ID membedakan percobaan.

## REQ-AUT-006 · masuk dengan email dan sandi

- Kredensial benar untuk user dan tenant aktif menghasilkan token sesi yang diikat ke identitas dan tenant tersebut; web memvalidasi respons dan menetapkan cookie sesi.
- Login berhasil mencatat audit `auth.login`. Kredensial salah atau user/tenant tidak aktif menerima respons generik, tidak memperoleh token, dan tidak mengetahui apakah akun terdaftar.
- Endpoint dan halaman sudah ada pada baseline. Kriteria ini menjadi test plan terdaftar; bukti khusus alur baru tercatat pada [TEST-PLAN.md](TEST-PLAN.md).

## Status bukti pada branch task

Perubahan implementasi belum di-commit, sehingga tidak ada kriteria di atas yang dinyatakan terpenuhi permanen.

- Seluruh 49 tes integrasi API lulus di Docker. Verifikasi OpenAPI dan klien hasil generasi lulus untuk 20 path.
- Sebanyak 17 tes unit transport Resend memakai simulasi HTTP. Belum ada email yang dikirim ke penerima nyata.
- [Rencana pengujian dan catatan review](TEST-PLAN.md) membedakan bukti browser, integrasi, dan prasyarat produksi.

- REQ-IDN-001 · ADMIN hanya melalui provisioning internal, anggota lama tanpa kepemilikan dikarantina

- REQ-SES-001 · Token lama ditolak dan seed berulang tidak membuat bisnis tambahan
