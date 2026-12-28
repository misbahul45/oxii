# Rencana integration test

Gunakan PostgreSQL dan Redis lokal di Docker. Uji router/service/repository, tenant context, auth, job dispatch, lease ownership, checkpoint resume, outbox delivery, adapter tool, approval interrupt, provider failure, dan rekonsiliasi.

Test database memakai schema sementara yang menjalankan migrasi Alembic dari revision awal sampai head. Pastikan tes melihat constraint PostgreSQL nyata. Periksa valid insert, required field, FK/composite FK, unique tenant key, invalid amount/quantity/state, reservation, rollback, concurrency, idempotency, approval binding, outbox, migration, dan kompatibilitas metadata.

Untuk dua reservasi atas stok satu unit, kontrol concurrency secara deterministik. Satu transaksi menang. Transaksi lain harus ditolak atau menerima hasil konflik terdefinisi. Tidak boleh ada saldo negatif, reservasi ganda, atau event tanpa transaksi sumber.

[Matriks cakupan](../TEST-COVERAGE-MATRIX.md) · [test data](../TEST-DATA.md)

[Pengujian](../README.md)
