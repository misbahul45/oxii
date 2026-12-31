# Rencana integration test

Gunakan PostgreSQL dan Redis lokal di Docker. Uji router/service/repository, tenant context, auth, job dispatch, lease ownership, checkpoint resume, outbox delivery, adapter tool, approval interrupt, provider failure, dan rekonsiliasi.

Test database memakai schema sementara yang menjalankan migrasi Alembic dari revision awal sampai head. Pastikan tes melihat constraint PostgreSQL nyata. Periksa valid insert, required field, FK/composite FK, unique tenant key, invalid amount/quantity/state, reservation, rollback, concurrency, idempotency, approval binding, outbox, migration, dan kompatibilitas metadata.

Untuk dua reservasi atas stok satu unit, kontrol concurrency secara deterministik. Satu transaksi menang. Transaksi lain harus ditolak atau menerima hasil konflik terdefinisi. Tidak boleh ada saldo negatif, reservasi ganda, atau event tanpa transaksi sumber.

## Integrasi dua peran

Gunakan [matriks regresi](../TWO-ROLE-REGRESSION-AND-E2E.md) untuk kasus target berikut.

- Registrasi publik selalu `USER` dan input `ADMIN` ditolak.
- Concurrent onboarding menghasilkan tepat satu bisnis per `USER`.
- USER tidak dapat memilih atau mengakses bisnis lain. ADMIN dapat ada tanpa bisnis.
- Confirmation terikat pada USER, version, hash, expiry, dan reautentikasi.
- Payment callback duplikat, delayed, salah nominal, dan salah mata uang tidak menggandakan efek.
- Concurrent usage tidak melebihi kuota dan retry tidak membuat `UsageRecord` ganda.
- Suspended account, expired subscription, dan quota exhaustion memiliki behavior berbeda.
- ADMIN dapat mengelola metadata platform tetapi tidak membaca konten privat atau mengeksekusi AI pelanggan.
- RAG, memory, graph, checkpoint, cache, job, dan tool tetap berada dalam batas bisnis.

Konteks `tenant_id` internal boleh dipakai sebagai implementasi batas satu bisnis. Test tetap memverifikasi kepemilikan dari akun server-side, bukan selector dari klien.

[Matriks cakupan](../TEST-COVERAGE-MATRIX.md) · [test data](../TEST-DATA.md)

[Pengujian](../README.md)
