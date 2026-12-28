# Isolasi tenant

Tenant boundary berlaku pada API, repository, database, cache, event, job, file, retrieval, checkpoint, log, dan support tooling.

1. API mengambil tenant dari sesi/membership yang divalidasi; body/query tenant tidak mengubah scope.
2. Service memerlukan actor context typed dan tenant yang aktif.
3. Repository mengikat setiap query tenant dengan tenant ID dari context, bukan ID bebas dari LLM.
4. FK tenant-owned menggunakan pasangan `(tenant_id, resource_id)` bila relasi harus berada di tenant yang sama.
5. Cache key, idempotency key, job key, vector/search filter, dan cursor mencakup tenant scope.
6. Event serta job membawa tenant ID dan consumer memvalidasi ulang sebelum membaca data.
7. Support access memakai grant beralasan, terbatas, kedaluwarsa, dan diaudit.

Database RLS dapat menjadi defense in depth. Tentukan koneksi, policy, dan behavior saat tenant context kosong secara eksplisit sebelum mengklaim RLS sebagai kontrol yang aktif.

Test harus membuktikan bahwa dua tenant dapat memiliki SKU sama, tenant B tidak melihat objek tenant A, composite FK lintas tenant gagal, dan background job tanpa context ditolak.

[Daftar bagian](README.md)
