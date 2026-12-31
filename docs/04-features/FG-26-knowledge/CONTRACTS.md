# FG-26 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-KNO-001 · `POST /api/v1/knowledge/requests`. Masukan untuk menerbitkan revisi panduan retur mengikuti [alur](USER-FLOWS.md). Kembalikan status `published` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-KNO-001 · `knowledge.published.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-KNO-001 | `POST /api/v1/knowledge/requests` | EVT-KNO-001 | knowledge.published.v1 | PROPOSED |
| API-KNO-002 | `POST /api/v1/knowledge/documents/{document_id}/archive` | EVT-KNO-002 | knowledge.version_archived.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.

## Kandidat kontrak lokal TASK-KNO-001

Rute berikut aktif hanya saat API berjalan dalam mode `development` atau `test`. Kontrak publik untuk produksi tetap menunggu tinjauan PM.

| Rute | Masukan | Hasil |
|---|---|---|
| `GET /api/v1/knowledge/documents` | `workspace_slug`, `q` opsional, `limit` 1 sampai 50, `offset` mulai 0 | `data.items` berisi ID dokumen, ID versi aktif, topik, nomor versi, waktu terbit, digest, dan cuplikan 240 karakter. Pencarian memeriksa topik dan teks revisi aktif. |
| `GET /api/v1/knowledge/documents/{document_id}/versions` | `workspace_slug`, `limit` 1 sampai 50, `offset` mulai 0 | Daftar metadata versi dalam tenant. Teks revisi lama tidak dikirim lewat daftar ini. |
| `POST /api/v1/knowledge/uploads` | `multipart/form-data` dengan `workspace_slug`, `document_id`, `subject`, `version`, `file`, dan header `Idempotency-Key` | `data.status=published`, ID versi, jumlah segmen, dan SHA-256 berkas sumber. Batas berkas 5 MiB. MIME dideteksi dari isi. |
| `GET /api/v1/knowledge/versions/{version_id}` | `workspace_slug` | Revisi aktif beserta teks, digest, dan metadata sumber bila berkas diunggah. Revisi lama atau arsip ditolak. |

Unggahan menerima teks biasa, Markdown, CSV, JSON, HTML, dan XML yang aman. PDF, dokumen Office, gambar, dan berkas biner ditolak dengan `422`. Permintaan di atas batas ukuran ditolak dengan `413`. Sesi atau workspace yang tidak sah ditolak dengan `401` atau `403`. Konflik revisi dan penggunaan ulang key dengan isi berbeda menghasilkan `409`.
