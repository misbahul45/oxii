# Batasan yang diketahui

- Spesifikasi dan registry adalah bahan tinjauan. Katalog tidak berarti fitur siap dibangun.
- Seluruh entitas `DESIGN_ONLY` adalah rancangan; tidak ada model atau tabel aktif untuknya.
- RLS menutup kesalahan query tanpa tenant context pada 16 tabel baru, tetapi pemilik, superuser dan BYPASSRLS melewati kebijakan. GUC tenant dapat dipilih oleh pemegang credential role.
- Uji RLS lokal memakai role disposable yang tidak punya BYPASSRLS. Role produksi tidak diperiksa.
- Uji konkurensi membuktikan satu operasi bersyarat di satu baris saldo. Order confirmation service, retry policy, idempotency table dan fulfillment logic belum dibangun.
- EXPLAIN lokal memakai tabel kecil dan predicate sintetis. Angka waktunya tidak mewakili produksi.
- Verifikasi OpenAPI `/ready`, `doctor`, `infra:up`, `bun run check`, dan `bun run check:ci` lulus setelah stack Docker development dibangun ulang. Lint melaporkan dua peringatan navigasi Next tanpa error.
- Tidak ada test terhadap database produksi, deployment, backup restore atau k6.
