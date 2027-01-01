# FG-05 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

API-CMD-001 · `POST /api/v1/command-center/requests`. Masukan untuk memilih periode ringkasan penjualan mengikuti [alur](USER-FLOWS.md). Kembalikan status `visible` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-CMD-001 · `command_center.visible.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak dalam peninjauan

| ID | Operasi | Event ID | Event | Status |
|---|---|---|---|
| API-CMD-001 | `POST /api/v1/command-center/requests` | EVT-CMD-001 | command_center.visible.v1 | IN_REVIEW |
| API-CMD-002 | `POST /api/v1/command-center/period` | EVT-CMD-002 | command_center.period_selected.v1 | IN_REVIEW |

Lihat [bukti implementasi dan batas pengujian](../../11-engineering-loop/D2-EVIDENCE.md). Request/correlation ID berbeda dari `Idempotency-Key`.
