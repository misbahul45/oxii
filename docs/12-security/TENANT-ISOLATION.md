# Isolasi bisnis dan tenant

Satu `USER` memiliki paling banyak satu bisnis dan satu batas data. Arsitektur multi-tenant internal tetap dipakai untuk memisahkan pelanggan SaaS. `tenant_id` boleh tetap menjadi detail implementasi untuk bisnis tersebut.

1. API menyelesaikan akun dari session terverifikasi, lalu menyelesaikan bisnis dari `owner_user_id` pada data server.
2. `tenant_id`, `workspace_id`, `business_id`, slug, query, dan header dari klien bukan bukti otorisasi.
3. Service menerima context typed yang memuat `account_id`, `role`, `business_id`, status akun, dan correlation ID.
4. Repository mengikat setiap query pada bisnis dari context. Relasi owned memakai composite FK bila diperlukan.
5. Unique constraint pada `owner_user_id` dan transaksi mencegah bisnis ganda saat onboarding berjalan bersamaan.
6. Konteks RLS `app.tenant_id` dipasang dengan `SET LOCAL` dalam transaksi yang sama setelah kepemilikan terverifikasi. Konteks kosong menolak akses.
7. Cache key, idempotency key, job key, cursor, vector filter, search filter, dan storage key mencakup batas bisnis.
8. Event dan job membawa reference bisnis. Consumer dan delayed worker memvalidasi ulang sebelum membaca atau mengubah data.
9. Chat thread, checkpoint, retrieval, embeddings, knowledge, memory, graph, tool call, file, dan outcome tetap terisolasi per bisnis.
10. Subscription, usage, invoice, payment SaaS, dan support ticket mengikuti bisnis yang sama dan terpisah dari transaksi penjualan bisnis.

ADMIN tidak otomatis memiliki bisnis pelanggan dan tidak mendapat unrestricted RLS bypass. Query platform memakai boundary eksplisit untuk metadata yang diperlukan. Akses privat untuk dukungan memerlukan grant yang eksplisit, terbatas, kedaluwarsa, dapat dicabut, dan diaudit.

Test menggunakan restricted runtime identity tanpa `BYPASSRLS`. Test juga membuktikan pooled connection tidak membawa konteks ke transaksi berikutnya. Dua `USER` dapat memiliki SKU yang sama tanpa melihat objek satu sama lain. Composite FK lintas bisnis, job tanpa konteks, retrieval lintas bisnis, dan percobaan ADMIN membaca konten privat harus ditolak.

Cakupan test target ada di [regresi dua peran](../08-testing/TWO-ROLE-REGRESSION-AND-E2E.md) dan [pengujian database](../08-testing/database/README.md).

[Daftar bagian](README.md)
