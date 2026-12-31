# FG-37 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-BIL-001 · `POST /api/v1/billing/requests`. Masukan untuk memeriksa konsumsi kuota bulanan mengikuti [alur](USER-FLOWS.md). Kembalikan status `calculated` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-BIL-001 · `billing.calculated.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-BIL-001 | `POST /api/v1/billing/requests` | EVT-BIL-001 | billing.calculated.v1 | PROPOSED |
| API-BIL-002 | `POST /api/v1/billing/limits` | EVT-BIL-002 | billing.quota_limit_reached.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.

- API-PLN-001 · `POST /api/v1/plans` tersedia pada branch Plans. `EVT-PLN-001` (`plans.verified.v1`) masih usulan dan belum diterbitkan.

- API-SUB-001 · usulan POST /api/v1/subscriptions · EVT-SUB-001 · subscriptions.verified.v1

- API-PAY-001 · usulan POST /api/v1/payments · EVT-PAY-001 · payments.verified.v1

- API-MTR-001 · usulan POST /api/v1/usage · EVT-MTR-001 · usage.verified.v1

## Keputusan TASK-PLN-001

Katalog berlaku di tingkat platform. Mengikuti [ADR-008](../../03-architecture/TWO-ROLE-SAAS-ARCHITECTURE.md) dan [OWASP Authorization](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html), setiap operasi memeriksa sesi serta akun `ADMIN` aktif dan terverifikasi. Tenant internal `oxii-platform-internal` hanya untuk isolasi. ADMIN tidak boleh memiliki bisnis atau membership. `admin` lama tidak diberi hak baru. FG-04 tetap menjadi dependensi untuk bisnis USER. Daftar paket ADMIN tidak menerima ID bisnis.

- `GET /api/v1/plans` mengembalikan `data.items` berisi `current` dan `scheduled` per paket. `GET /api/v1/plans/{plan_id}/versions` mengembalikan paling banyak 20 revisi terbaru. `before_version` eksklusif.
- `POST /api/v1/plans` menerima `plan_id`, `expected_version`, `effective_at`, `reason`, `confirm=true` dan perubahan `price` atau `entitlement_changes`. Harga IDR bulat hingga 12 digit. Hanya Trial gratis. Hak tanpa batas memiliki `enabled=true` dan `quota_limit=null`. Pasangan fitur dan metrik harus ada dan unik.
- `effective_at=null` berarti langsung. Jadwal UTC harus di masa depan. Satu jadwal terbuka per paket. Setiap revisi menyimpan semua hak, harga, waktu, aktor, alasan dan korelasi. Revisi pertama dari seed lokal memiliki aktor `null`. Periode berbayar perlu menyimpan pasangan `plan_id` dan `version` saat implementasi SUB.
- [Kunci baris PostgreSQL](https://www.postgresql.org/docs/current/explicit-locking.html#LOCKING-ROWS) pada akun penulis lalu revisi pertama paket mengurutkan perubahan. Kunci idempotensi berlaku untuk satu ADMIN dan operasi ini sepanjang umur revisi. Pengulangan identik mengembalikan hasil asli setelah pemeriksaan izin. Isi berbeda, versi usang atau jadwal bertumpuk menghasilkan `409`. Validasi gagal tidak menyimpan kunci. Tidak ada mutasi pada peran akun.

Setelah menunggu kunci paket, server memeriksa ulang sesi dan menahan kunci baca sesi sampai transaksi selesai. Pemeriksaan ini juga berlaku sebelum mengembalikan hasil pengulangan. Jika sesi dicabut selama menunggu, server menolak penulisan dengan `401`.

Skema terbitan ada di [OpenAPI](../../../packages/contracts/openapi.json). [Bukti dan cara mengulang](TEST-PLAN.md#task-pln-001).
