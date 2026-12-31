# FG-04 · Rencana pengujian

Bisnis Saya. D1 menentukan bisnis dari sesi. WSP-001 dan WSP-002 hanya arsip.

- UT-BIZ-001, IT-BIZ-001, E2E-BIZ-001 · Dua registrasi serentak menghasilkan satu bisnis, akses silang ditolak
- UT-PRF-001, IT-PRF-001, E2E-PRF-001 · Profil tersimpan tanpa pemilih slug, undangan dan rute ganti bisnis ditutup
- UT-ISO-001, IT-ISO-001, E2E-ISO-001 · Konflik multi-bisnis masuk karantina, transaksi lama utuh dan RLS menolak akun kedua

## Arsip sebelum migrasi dan referensi ID

- **Unit**: validasi memilih ruang kerja berdasarkan slug, aturan BR-WSP-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-02.
- **E2E**: jalankan [UF-WSP-001](USER-FLOWS.md) sebagai pemilik; pastikan hanya data ruang kerja terpilih yang tampil terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Verifikasi lokal Docker pada 29 Desember 2026 dijalankan pada branch `feat/fg04-task-wsp-001-workspace`.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-WSP-001 | UT | US-WSP-001 | UF-WSP-001 | passed (Docker unit) |
| IT-WSP-001 | IT | US-WSP-001 | UF-WSP-001 | passed (Docker integration, PostgreSQL disposable schema) |
| E2E-WSP-001 | E2E | US-WSP-001 | UF-WSP-001 | passed (Docker Playwright, BFF routes simulated) |
| K6-WSP-001 | K6 | US-WSP-001 | UF-WSP-001 | planned |
| UT-WSP-002 | UT | US-WSP-002 | UF-WSP-002 | passed (Docker unit) |
| IT-WSP-002 | IT | US-WSP-002 | UF-WSP-002 | passed (Docker integration, PostgreSQL disposable schema) |
| E2E-WSP-002 | E2E | US-WSP-002 | UF-WSP-002 | passed (Docker Playwright, BFF routes simulated) |
| K6-WSP-002 | K6 | US-WSP-002 | UF-WSP-002 | planned |

## Bukti verifikasi Docker (2026-12-29)

- `ruff check`, `ruff format --check` (112 berkas), `mypy --strict` (92 berkas): passed.
- `bun run generate:api -- --verify`: passed (`29 paths`, sinkron dengan Orval v8.56.0).
- `bun run check:ci`: exit 0 (format, lint 0 error / 2 warning Next pre-existing, typecheck, build, web unit 29 berkas / 168 tes, API unit 78 passed, API integration 66 passed, smoke passed).
- `docker compose -f compose.yaml -f compose.dev.yaml --profile testing run --rm e2e`: exit 0 (`26 passed` termasuk `e2e/workspace.spec.ts`).
- Batas yang belum dijalankan: k6 workload, role DB runtime non-owner produksi, RLS pada `workspace_settings` (ditunda untuk menjaga invarians 16 tabel foundation pada `test_foundation.py`), serta E2E workspace tanpa stub BFF.
