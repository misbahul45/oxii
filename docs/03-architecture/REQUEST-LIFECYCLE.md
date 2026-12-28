# Siklus request

```mermaid
sequenceDiagram
  participant B as Browser
  participant W as Next.js
  participant A as FastAPI
  participant D as PostgreSQL
  B->>W: aksi, sesi, dan request ID
  W->>A: request typed + token server-side
  A->>A: validasi schema, actor, tenant, role
  A->>D: baca state dan versi dalam tenant scope
  D-->>A: hasil query
  A->>D: commit mutasi, audit, dan outbox bila perlu
  D-->>A: hasil commit
  A-->>W: response typed + request ID
  W-->>B: UI state dan hasil aman
```

Request baca berakhir setelah akses tervalidasi dan response diserialisasi. Request mutasi memvalidasi input, hak actor, ownership, version, dan idempotency sebelum commit. API baru mengembalikan sukses setelah commit.

Request yang menjadwalkan pekerjaan mengembalikan `job_id` dan status penerimaan. Job berjalan di jalur signed callback terpisah. Browser polling atau menerima status berikutnya, lalu UI membedakan queued/running/unknown dari hasil selesai.

Request ID membantu diagnosis. Ia tidak menggantikan auth, tenant ID, atau idempotency key.

[Daftar bagian](README.md)
