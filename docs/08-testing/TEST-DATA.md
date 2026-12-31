# Data pengujian

[Regresi dan E2E dua peran](TWO-ROLE-REGRESSION-AND-E2E.md) adalah acuan kanonik untuk fixture target.

## Akun dan bisnis sintetis

| Fixture | Bentuk |
|---|---|
| ADMIN demo | Satu `ADMIN` aktif tanpa bisnis dan tanpa ownership pelanggan |
| USER A | Satu `USER` aktif dengan satu bisnis Keripik Nusantara dan development full-access subscription |
| USER B | Satu `USER` aktif dengan satu bisnis berbeda untuk isolasi |
| Onboarding | USER baru tanpa bisnis selesai, request bersamaan, dan retry dengan idempotency key sama |
| Account state | `PENDING_VERIFICATION`, `ACTIVE`, `SUSPENDED`, dan `DEACTIVATED` |
| Legacy | Pemilik bisnis lama yang valid, admin platform valid, former employee, ambiguous owner, dan multi-workspace conflict |

USER A dan USER B dapat memakai SKU yang sama. Object ID, pelanggan, transaksi, knowledge, memory, subscription, dan usage tetap berbeda. Tidak ada akun cashier, manager, staff, analyst, atau anggota tim.

## Domain dan boundary

| Fixture | Bentuk |
|---|---|
| Plan | Trial, Starter, Professional, Business, aktif, archived, dan development full-access |
| Subscription | Semua status target, periode valid, overlap, upgrade, downgrade, cancellation, dan recovery |
| Payment sandbox | Sukses, gagal, signature palsu, duplicate, delayed, timeout, amount mismatch, dan currency mismatch |
| Usage | AI request/token, document, OCR, storage, import, sync, integration, automation, kuota habis, dan konkurensi |
| Confirmation | Proposal valid, expired, revised, canceled, hash berubah, reautentikasi kedaluwarsa, dan retry |
| Inventory | Stok fisik 1 tanpa reservasi awal dan dua request berebut unit |
| Money dan quantity | 0, negatif, 1, 1,001, pecahan tiga digit, dan batas nilai API |
| Knowledge dan AI | Versi aktif, revoked, konflik, prompt injection, cross-business retrieval, memory, dan checkpoint |
| Waktu | Timestamp UTC tetap, timezone bisnis berbeda, window start-inclusive/end-exclusive, dan expiry |
| Job dan provider | Sukses, terminal failure, transient timeout, unknown outcome, lease conflict, dan retry |

Gunakan nama dan kontak sintetis yang tidak menunjuk orang nyata. Jangan salin token, email pelanggan, kartu, atau payload produksi. Tetapkan clock dan random seed bila behavior bergantung pada waktu atau urutan.

Setiap suite membuat bisnis unik dan membersihkan hanya schema atau fixture miliknya. Jangan menggunakan `db:reset`. Test migration membuat schema sementara dan melepasnya setelah selesai. Tidak ada charge nyata atau pengiriman eksternal.

[Daftar bagian](README.md)
