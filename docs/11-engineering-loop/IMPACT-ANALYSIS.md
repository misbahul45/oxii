# IMPACT-ANALYSIS

Sebelum edit, baca data shape dan telusuri setiap caller serta artefak yang memakai shape itu. Periksa route/client, model, tenant ownership, FK, indeks, background job, events, permissions, BDD dan registry.

Catat tabel yang dapat disentuh, migration path, compatibility untuk deploy web/API terpisah, failure state, retry/idempotency, rollback, monitoring dan test yang membuktikan hasil. Jangan mengasumsikan fitur yang belum diimplementasikan sebagai consumer.

Untuk perubahan kecil yang melebar, pakai skill blast-radius. Untuk keputusan domain, tetapkan schema, tabel dan shared state sebelum logic.

[Daftar bagian](README.md)
