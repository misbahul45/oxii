# FG-02 · DATA-MODEL

Pendaftaran publik selalu USER. ADMIN diprovisikan secara internal.

Semua perubahan skema di bawah berasal dari migrasi `b7f1c4d92e30` ([apps/api/migrations/versions/b7f1c4d92e30_auth_lifecycle.py](../../../apps/api/migrations/versions/b7f1c4d92e30_auth_lifecycle.py)) di atas `2a91d8c60f4e`. Migrasi dan model ini sudah ada pada `master`.

## Tabel yang berubah

- `users`: kolom baru `email_verified_at` (nullable). `status` kini memakai nilai `pending_verification`, `active`, dan `deactivated`.
- `tenants`: skema tidak berubah. Registrasi membuat satu tenant baru dengan `status = pending_verification` dan slug `ws-` diikuti hex acak; tenant dan user pemiliknya diaktifkan bersama saat verifikasi email. Satu registrasi satu tenant, tanpa tabel workspace kedua.

## Tabel baru

| Tabel | Isi | Catatan |
|---|---|---|
| `auth_tokens` | Token sekali pakai `purpose` `verify` atau `reset` | Hanya hash SHA-256 yang disimpan; `consumed_at` dan `revoked_at` menjalankan sekali pakai; TTL verifikasi 24 jam, reset 1 jam. |
| `auth_email_deliveries` | Outbox pengiriman tautan | Barisnya commit bersama token sehingga kegagalan transport tidak menghilangkan niat kirim; status `pending`, `sent`, `failed` dengan backoff 30 detik hingga 1 jam dan maksimum 5 percobaan. |
| `auth_idempotency_records` | Satu baris per `Idempotency-Key` | Menyimpan operasi, hash permintaan berkunci HMAC, hasil, dan TTL 24 jam. |
| `auth_sessions` | Sesi sisi server | Login menulis barisnya; `revoked_at` dan `revoked_reason` menjalankan pencabutan; pemeriksaan identitas membaca baris yang masih hidup pada setiap permintaan terlindungi. |
| `auth_rate_limit_buckets` | Penghitung jendela tetap 1 jam | Menyimpan rate limit di PostgreSQL, bukan Redis, agar kendala anti-enumerasi tetap berjalan saat Redis mati. |

Tabel `sessions` yang lama berstatus `DESIGN_ONLY` di [cakupan tabel](../../06-database/TABLE-COVERAGE.md) tetap tidak dipakai; nama tabel sesi yang diimplementasikan adalah `auth_sessions`. Periksa [kamus data](../../06-database/DATA-DICTIONARY.md) dan registri [database-tables](../../registry/database-tables.json) sebelum merancang migrasi lanjutan.

## Keputusan tenant dan RLS

- Autentikasi bekerja sebelum pemilihan tenant: login hanya memeriksa user dan tenant aktif, dan tiap token sesi mengikat `tenant_id` milik user.
- RLS baru hanya menyentuh 16 tabel fondasi operasional. Tabel `auth_*` di atas tidak mengaktifkan RLS dan tidak mengubah keputusan itu.
- Retensi penonaktifan akun default 30 hari lewat `auth_deactivation_retention_days`.
