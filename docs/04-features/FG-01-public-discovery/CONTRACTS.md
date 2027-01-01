# FG-01 · CONTRACTS

Pengunjung melihat harga per bisnis. Pendaftaran selalu menghasilkan USER.

API-PUB-001 · `GET /`. Masukan untuk membuka ringkasan produk mengikuti [alur](USER-FLOWS.md). Kembalikan status `published` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-PUB-001 · `public_discovery.published.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak dalam peninjauan

| ID | Operasi | Event ID | Event | Status |
|---|---|---|---|
| API-PUB-001 | `GET /` | EVT-PUB-001 | public_discovery.published.v1 | IN_REVIEW |
| API-PUB-002 | `GET /api/v1/help` | EVT-PUB-002 | public_help.viewed.v1 | IN_REVIEW |

Lihat [bukti implementasi dan batas pengujian](../../11-engineering-loop/D2-EVIDENCE.md). Request/correlation ID berbeda dari `Idempotency-Key`.
