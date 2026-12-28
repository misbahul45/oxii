# Arsitektur event

Event menyatakan fakta yang telah commit. API menulis event dan perubahan domain dalam transaksi yang sama melalui outbox. Dispatcher menerbitkan event sesudah commit. Consumer mengakui deduplikasi dan dapat mengulang pemrosesan tanpa membuat efek bisnis kedua.

Envelope memuat ID unik, nama bertanggal versi, tenant bila relevan, aggregate ID, waktu UTC, correlation/causation ID, dan payload typed. Event tidak memuat kredensial, isi file mentah, atau data tenant lain. Versi skema baru tetap dapat dibaca consumer lama selama masa kompatibilitas.

Event registry menentukan ID, nama, feature pemilik, dan status proposal. [Skema event](../07-contracts/EVENT-SCHEMAS.md) menjelaskan envelope dan kompatibilitas. Jangan menyamakan event internal dengan webhook publik.

[Daftar bagian](README.md)
