# FG-09 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

API-CAM-001 · `POST /api/v1/marketing/requests`. Masukan untuk menyusun kampanye dengan batas biaya mengikuti [alur](USER-FLOWS.md). Kembalikan status `draft` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-CAM-001 · `marketing.draft.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak dalam peninjauan

| ID | Operasi | Event ID | Event | Status |
|---|---|---|---|
| API-CAM-001 | `POST /api/v1/marketing/requests` | EVT-CAM-001 | marketing.draft.v1 | IN_REVIEW |
| API-CAM-002 | `POST /api/v1/campaigns/{campaign_id}/approval` | EVT-CAM-002 | campaign.approved.v1 | IN_REVIEW |

Lihat [bukti implementasi dan batas pengujian](../../11-engineering-loop/D2-EVIDENCE.md). Request/correlation ID berbeda dari `Idempotency-Key`.
