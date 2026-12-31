# FG-02 · Resend auth email delivery

Pendaftaran publik selalu USER. ADMIN diprovisikan secara internal.

Modul `apps/api/oxii/infrastructure/auth_mail.py` mengirim email verifikasi dan
pengaturan ulang kata sandi melalui HTTPS API Resend untuk TASK-AUT-001 dan
alur verifikasi email FG-02.

- [API Resend](https://resend.com/docs/api-reference/emails/send-email)
- [Idempotency keys](https://resend.com/docs/dashboard/emails/idempotency-keys)
- [Resend CLI](https://resend.com/docs/cli)

## Kontrak

```python
async def send_auth_email(
    *, recipient: str, purpose: Literal["verify", "reset"], token: str, delivery_id: str
) -> None
```

- `purpose="verify"` menautkan `{WEB_BASE_URL}/auth/email/verify#token=...`
- `purpose="reset"` menautkan `{WEB_BASE_URL}/auth/password/reset#token=...`
- `delivery_id` menjadi header `Idempotency-Key` Resend sehingga retry aman;
  kunci dengan payload berbeda mengembalikan 409 dari Resend.
- Kegagalan konfigurasi, sandbox, jaringan, atau respons non-2x dinaikkan
  sebagai `RuntimeError` tersanitasi. Pesan tidak pernah memuat token, kunci
  API, isi respons, atau detail jaringan. Tidak ada fallback pengiriman.

## Variabel lingkungan

| Variabel | Dev | Produksi |
| --- | --- | --- |
| `RESEND_API_KEY` | kunci dev, disimpan di luar repo dan diinjeksikan eksplisit ke lingkungan proses | wajib, kunci terbatas `sending_access` untuk satu domain terverifikasi |
| `RESEND_FROM_EMAIL` | opsional, default `OXII <onboarding@resend.dev>` | wajib, domain terverifikasi |
| `RESEND_DEV_RECIPIENT` | default `delivered@resend.dev`, satu-satunya penerima yang diizinkan | tidak dipakai |
| `WEB_BASE_URL` | boleh http lokal | wajib HTTPS, URL OXII saat ini `https://oxii-beta.vercel.app` |

Asal tautan selalu `WEB_BASE_URL` dari settings; tidak pernah dibangun dari
input request. Token hanya berada di fragmen URL sehingga tidak pernah
terkirim dalam URL permintaan halaman. Formulir mengirim token dalam badan
POST saat pengguna mengonfirmasi. Modul tidak mencatat token.

## Isolasi lingkungan

- `development`/`test`: hanya satu kotak surat `@resend.dev` yang diizinkan,
  dibaca dari `RESEND_DEV_RECIPIENT` (default `delivered@resend.dev`). Penerima
  lain, termasuk alamat `@resend.dev` lain, ditolak sebelum ada permintaan HTTP.
- `preview`/`production`: penerima `@resend.dev` dan pengirim sandbox
  `onboarding@resend.dev` ditolak. Gunakan URL HTTPS proyek untuk
  `WEB_BASE_URL` dan isi `RESEND_FROM_EMAIL` dengan pengirim terverifikasi.

## Setup CLI pengembangan

1. Instal CLI: `brew install resend/cli/resend` atau `npm install -g resend-cli`.
2. Masuk: `resend login`.
3. Buat kunci pengembangan: `resend api-keys create --name "OXII dev" --permission sending_access`.
4. Simpan kunci di luar repositori (pengelola rahasia atau berkas di luar
   checkout). Jangan pernah menuliskannya ke `apps/api/.env` atau berkas lain
   di dalam repo. Simpan hanya baris `RESEND_API_KEY=<nilai>` dalam berkas privat dengan izin `0600`. Gunakan perintah berikut setiap kali membuat ulang container API development.

   ```bash
   OXII_RESEND_ENV_FILE="$HOME/.config/resend/oxii-development.env" docker compose -f compose.yaml -f compose.dev.yaml up -d --no-deps api
   ```
5. Uji lokal memakai satu penerima `@resend.dev` dari `RESEND_DEV_RECIPIENT`
   (default `delivered@resend.dev`). Tidak perlu verifikasi domain.

Tidak ada pengiriman langsung dari sesi agen atau uji otomatis; semua uji
memakai `httpx.MockTransport`.

## Setup produksi

Alias Vercel digunakan untuk membuka tautan. Domain pengirim memerlukan akses DNS tersendiri. Pada pemeriksaan terakhir, `ceria.cloud` belum terverifikasi di Resend. Belum ada kunci produksi OXII yang dibuat.

1. `resend domains create --name <domain>` lalu tambahkan rekaman DNS
   SPF, DKIM, dan DMARC yang dicetak CLI, kemudian verifikasi domain.
2. Buat kunci terbatas: `resend api-keys create --name "OXII production"
   --permission sending_access --domain-id <id>`. Jangan pakai kunci
   full access `re_*` tanpa batasan.
3. Set `RESEND_API_KEY` dan `RESEND_FROM_EMAIL="OXII <noreply@<domain>>"`
   di environment variables Vercel untuk proyek `oxii`.
4. Pastikan `WEB_BASE_URL=https://oxii-beta.vercel.app`.

Kunci produksi hanya disimpan di Vercel; jangan pernah di-commit.

## Uji

`apps/api/tests/unit/test_auth_mail.py` mencakup payload branded, tautan per
tujuan, idempotency key, escape token di HTML, penerima dev di luar kotak
surat tunggal, kotak surat dev selain yang diizinkan, kewajiban
`RESEND_DEV_RECIPIENT` berakhiran `@resend.dev`, penolakan penerima dan
pengirim sandbox di produksi, kewajiban https produksi, konfigurasi hilang,
pemuatan kunci dari `.env` melalui settings, dan sanitisasi kesalahan.
Jalankan di Docker:

```sh
docker compose -f compose.yaml -f compose.dev.yaml exec -w /workspace/apps/api api \
  uv run --locked pytest tests/unit/test_auth_mail.py
```
