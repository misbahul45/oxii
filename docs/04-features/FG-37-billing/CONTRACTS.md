# FG-37 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

API-BIL-001 · `POST /api/v1/billing/requests`. Masukan untuk memeriksa konsumsi kuota bulanan mengikuti [alur](USER-FLOWS.md). Kembalikan status `calculated` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-BIL-001 · `billing.calculated.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak dalam peninjauan

| ID | Operasi | Event ID | Event usulan | Status |
|---|---|---|---|
| API-BIL-001 | `POST /api/v1/billing/requests` | EVT-BIL-001 | billing.calculated.v1 | IN_REVIEW |
| API-BIL-002 | `POST /api/v1/billing/limits` | EVT-BIL-002 | billing.quota_limit_reached.v1 | IN_REVIEW |

Rute tercantum dalam OpenAPI. [Bukti D3](../../11-engineering-loop/D3-EVIDENCE.md) memisahkan verifikasi lokal dari penerbitan event eksternal. Request/correlation ID berbeda dari `Idempotency-Key`.

- API-PLN-001 · `POST /api/v1/plans` tersedia pada branch Plans. `EVT-PLN-001` (`plans.verified.v1`) masih usulan dan belum diterbitkan.

- [API-SUB-001](#api-sub-001) · `POST /api/v1/subscriptions` · `IN_REVIEW`. `EVT-SUB-001` (`subscriptions.verified.v1`) belum diterbitkan.

- API-PAY-001 · POST /api/v1/payments · EVT-PAY-001 · payments.verified.v1

- API-MTR-001 · POST /api/v1/usage · EVT-MTR-001 · usage.verified.v1

## Keputusan TASK-PLN-001

Katalog berlaku di tingkat platform. Mengikuti [ADR-008](../../03-architecture/TWO-ROLE-SAAS-ARCHITECTURE.md) dan [OWASP Authorization](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html), setiap operasi memeriksa sesi serta akun `ADMIN` aktif dan terverifikasi. Tenant internal `oxii-platform-internal` hanya untuk isolasi. ADMIN tidak boleh memiliki bisnis atau membership. `admin` lama tidak diberi hak baru. FG-04 tetap menjadi dependensi untuk bisnis USER. Daftar paket ADMIN tidak menerima ID bisnis.

- `GET /api/v1/plans` mengembalikan `data.items` berisi `current` dan `scheduled` per paket. `GET /api/v1/plans/{plan_id}/versions` mengembalikan paling banyak 20 revisi terbaru. `before_version` eksklusif.
- `POST /api/v1/plans` menerima `plan_id`, `expected_version`, `effective_at`, `reason`, `confirm=true` dan perubahan `price` atau `entitlement_changes`. Harga IDR bulat hingga 12 digit. Hanya Trial gratis. Hak tanpa batas memiliki `enabled=true` dan `quota_limit=null`. Pasangan fitur dan metrik harus ada dan unik.
- `effective_at=null` berarti langsung. Jadwal UTC harus di masa depan. Satu jadwal terbuka per paket. Setiap revisi menyimpan semua hak, harga, waktu, aktor, alasan dan korelasi. Revisi pertama dari seed lokal memiliki aktor `null`. Periode berbayar perlu menyimpan pasangan `plan_id` dan `version` saat implementasi SUB.
- [Kunci baris PostgreSQL](https://www.postgresql.org/docs/current/explicit-locking.html#LOCKING-ROWS) pada akun penulis lalu revisi pertama paket mengurutkan perubahan. Kunci idempotensi berlaku untuk satu ADMIN dan operasi ini sepanjang umur revisi. Pengulangan identik mengembalikan hasil asli setelah pemeriksaan izin. Isi berbeda, versi usang atau jadwal bertumpuk menghasilkan `409`. Validasi gagal tidak menyimpan kunci. Tidak ada mutasi pada peran akun.

Setelah menunggu kunci paket, server memeriksa ulang sesi dan menahan kunci baca sesi sampai transaksi selesai. Pemeriksaan ini juga berlaku sebelum mengembalikan hasil pengulangan. Jika sesi dicabut selama menunggu, server menolak penulisan dengan `401`.

Skema terbitan ada di [OpenAPI](../../../packages/contracts/openapi.json). [Bukti dan cara mengulang](TEST-PLAN.md#task-pln-001).

## API-SUB-001

`GET /api/v1/subscriptions` mengembalikan `current` (langganan, revisi paket, kuota dan jadwal, atau `null` sebelum Trial), `cancel_at_period_end`, `plans` (penawaran aktif beserta versi) dan `history` (maksimal 20 permintaan terbaru sejak migrasi). Halaman `/billing` menggunakan BFF dengan nama sumber yang sama. `GET /api/v1/subscriptions/current` tetap mengembalikan `404` sebelum Trial.

[Skema perintah](subscription-command.schema.json) berlaku untuk permintaan eksplisit. Untuk kompatibilitas, API tetap menerima `{}` untuk Trial dan tiga kolom perubahan paket tanpa `action` atau `confirm` dari klien lama. BFF hanya menerima `{}` atau perintah eksplisit. Lihat [OpenAPI](../../../packages/contracts/openapi.json) untuk seluruh bentuk yang diterima.

`POST /api/v1/subscriptions` menerima JSON dan `Idempotency-Key` UUID. BFF memeriksa asal permintaan. Server memeriksa sesi USER aktif dan [bisnis terverifikasi](DEPENDENCIES.md#dep-bil-001) sebelum membaca langganan atau hasil pengulangan. Klien tidak boleh memasok identitas, status, harga, waktu efektif atau bukti pembayaran.

| Perintah | Masukan selain `action` dan `confirm=true` | Hasil |
|---|---|---|
| `START_TRIAL` | `expected_version=0` | Server memilih revisi Trial yang berlaku. Satu masa coba per bisnis, termasuk setelah kedaluwarsa. |
| `CHANGE_PLAN` | `expected_version` positif, `plan_id` UUID dan `plan_version` positif | Checkout mengakhiri Trial segera. Paket berbayar aktif berubah pada awal periode berikutnya. Periode baru menunggu verifikasi PAY. |
| `CANCEL_AT_PERIOD_END` | `expected_version` positif | Hentikan perpanjangan. Pertahankan hak periode aktif sampai batas eksklusifnya. |

Contoh perubahan paket dengan revisi katalog 3 dan versi langganan 7:

```json
{
  "action": "CHANGE_PLAN",
  "expected_version": 7,
  "plan_id": "30000000-0000-4000-8000-000000000003",
  "plan_version": 3,
  "confirm": true
}
```

Respons POST `200`, `Cache-Control: no-store`. `request_id` mengidentifikasi permintaan. `data.subscription` memuat `period_start`, `period_end`, `plan_id`, `plan_version`, status dan versi periode. `data.scheduled` memuat periode mendatang atau `null`. Muat ulang GET untuk status terkini sesudah pengulangan. Browser tidak dapat mengaktifkan paket berbayar.

Kunci idempotensi terikat ke akun, bisnis dan operasi. Dalam satu transaksi, kunci bisnis sebelum membuat langganan pertama, lalu kunci langganan jika ada. Periksa ulang otorisasi setelah menunggu. Kembalikan hasil asli untuk kunci dan isi identik sebelum memeriksa versi. Tolak isi berbeda dengan `409 IDEMPOTENCY_CONFLICT`. Untuk perintah baru, cek versi langganan, revisi katalog dan transisi. Tolak perubahan kedua yang bertentangan dengan jadwal terbuka. Simpan revisi harga, versi langganan berikutnya, riwayat, audit dan hasil idempotensi secara atomik. Kegagalan tidak boleh menyisakan efek parsial.

Gunakan [kontrak error](../../07-contracts/ERROR-CONTRACTS.md). Sesi tidak sah `401`, ADMIN atau kepemilikan tidak sah `403`, paket tidak ditemukan `404`, versi usang atau transisi tidak sah `409`, bentuk tidak sah `422`. Jangan ungkap data bisnis lain. TASK-PAY-001 harus memverifikasi tanda tangan, penyedia, ID pengiriman, faktur, nominal, mata uang dan periode sebelum memanggil fungsi internal aktivasi. Checkout nyata belum tersedia.
