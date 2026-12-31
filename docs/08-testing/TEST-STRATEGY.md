# Strategi pengujian

Test mengunci hasil yang dilihat caller dan efek persisten. Spesifikasi BDD tidak dianggap lulus sampai step executable yang bermakna dan test terkait berjalan.

## Urutan bukti

1. Unit test menguji aturan domain murni, batas angka, transisi, dan policy.
2. Test PostgreSQL memeriksa constraint, rollback, business scope, dan concurrency dengan database nyata.
3. Integration test memeriksa service, Redis, dispatch, checkpoint, outbox, provider adapter, dan approval boundary.
4. Browser E2E memeriksa journey yang dilalui pengguna, UI states, dan hasil API/database.
5. k6 menguji beban terisolasi sesudah endpoint dan workload yang dimaksud benar-benar ada.
6. AI evaluation mengukur kualitas probabilistik terhadap corpus beku; hasilnya tidak menggantikan test deterministic.

## Bukti wajib

Simpan commit, waktu UTC, image/tag lingkungan, command, fixture/corpus version, jumlah lulus/gagal, coverage bila diminta, dan artifact path. Masking berlaku pada log, trace, screenshot, dan URL. Hasil lama tidak menjadi hasil HEAD baru.

Setiap rule deterministik memiliki test positif, penolakan, dan boundary bila applicable. Uji isolasi bisnis, approval, idempotency, dan audit memverifikasi efek akhir, bukan private helper.

## Regresi target dua peran

Gunakan [matriks regresi dan E2E dua peran](TWO-ROLE-REGRESSION-AND-E2E.md) untuk model `ADMIN`/`USER`. Urutan bukti target mengikuti kontrak D1, D3, dan PM AI.

1. Contract test memeriksa role, business context, confirmation, subscription, usage, admin, dan schema AI.
2. Database test memeriksa unique ownership, subscription period, usage counter, migration, dan RLS dengan identity terbatas.
3. Integration test memeriksa concurrent onboarding, callback duplikat, quota race, approval recheck, dan isolasi job.
4. Browser E2E memeriksa journey USER, ADMIN, subscription, isolasi, migrasi, UI state, dan recovery.
5. AI evaluation memeriksa grounding, abstain, cross-business retrieval, tool choice, dan outcome.

## Baseline terukur sesi ini

| Pemeriksaan | Hasil aktual | Interpretasi |
|---|---|---|
| Web coverage | `docker compose -f compose.yaml -f compose.dev.yaml exec -w /workspace/apps/web web bun run test:coverage`; 11 file dan 47 tes lulus; statements 88.48%, branches 78.78%, functions 88.05%, lines 91.86% | baseline kode yang tercakup pada run ini, bukan coverage feature backlog |
| API unit-only | perintah `bun run test:coverage` di service Docker `api`; 5 passed, 8 deselected; statement coverage 50% dari 2,323 statements (1,166 miss) | angka mencakup kode API saat ini, bukan feature backlog; test integrasi dijalankan terpisah |
| API integration | `bun run test:integration` dalam Docker; 12 passed, termasuk 8 foundation tests | test integrasi lokal lulus pada run yang dilaporkan orchestrator |
| Smoke | `bun run smoke` dalam Docker; passed | bukti untuk jalur smoke yang dikonfigurasi, bukan seluruh feature group |
| Browser E2E | Compose testing run dengan `--rm --no-deps`, `E2E_BASE_URL=http://localhost:3000`, service `e2e`; 2 dari 2 lulus | suite sempit; belum membuktikan seluruh journey di registry |

Run API yang lebih awal saat `migrations/env.py` sedang diedit gagal dengan 9 passed, 1 failed, 3 errors dan `IndentationError`. Hasil itu sudah digantikan oleh laporan unit dan integration yang lebih baru; jangan gabungkan hitungannya. Jangan menambahkan persentase coverage target untuk seluruh feature tanpa laporan yang memetakan source dan test aktual.

[Matriks feature](TEST-COVERAGE-MATRIX.md) · [Data uji](TEST-DATA.md)

[Daftar bagian](README.md)
