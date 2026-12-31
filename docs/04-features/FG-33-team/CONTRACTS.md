# FG-33 · CONTRACTS

Pensiun. Simpan audit lama. Tutup undangan, keanggotaan dan pengalihan peran.

## Arsip sebelum migrasi dan referensi ID

Usulan API-TEM-001 · `POST /api/v1/team/requests`. Masukan untuk mengundang anggota dengan peran terbatas mengikuti [alur](USER-FLOWS.md). Kembalikan status `invited` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-TEM-001 · `team.invited.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-TEM-001 | `POST /api/v1/team/requests` | EVT-TEM-001 | team.invited.v1 | PROPOSED |
| API-TEM-002 | `POST /api/v1/team/members/{member_id}/remove` | EVT-TEM-002 | team.member_removed.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
