# FG-31 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

API-INT-001 · `POST /api/v1/integrations/requests`. Masukan untuk mengizinkan koneksi baca katalog mengikuti [alur](USER-FLOWS.md). Kembalikan status `connected` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-INT-001 · `integrations.connected.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak dalam peninjauan

| ID | Operasi | Event ID | Event usulan | Status |
|---|---|---|---|
| API-INT-001 | `POST /api/v1/integrations/requests` | EVT-INT-001 | integrations.connected.v1 | IN_REVIEW |
| API-INT-002 | `POST /api/v1/integrations/{integration_id}/disconnect` | EVT-INT-002 | integration.disconnected.v1 | IN_REVIEW |

Rute tercantum dalam OpenAPI. [Bukti D3](../../11-engineering-loop/D3-EVIDENCE.md) memisahkan verifikasi lokal dari penerbitan event eksternal. Request/correlation ID berbeda dari `Idempotency-Key`.
