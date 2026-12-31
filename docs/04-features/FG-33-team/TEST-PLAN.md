# FG-33 · Rencana pengujian

Pensiun. Simpan audit lama. Tutup undangan, keanggotaan dan pengalihan peran.

## Arsip sebelum migrasi dan referensi ID

- **Unit**: validasi mengundang anggota dengan peran terbatas, aturan BR-TEM-001, konflik versi, idempotency key, HMAC-SHA256 blinded token, penolakan field `permissions` dari klien (`extra="forbid"`), dan skema Zod/API frontend (`apps/api/tests/unit/test_team_contract.py`, `apps/web/src/features/team/team.test.ts`, `apps/web/src/features/team/components/team-ui.test.tsx`).
- **Integrasi**: constraint PostgreSQL, partial unique index `uq_team_invitations_pending_tenant_email`, isolasi tenant, transaksi atomik, pengalihan pekerjaan aktif (`job.reassigned`), pencabutan sesi tenant-scoped, auto-expiry undangan lewat tenggat, pencegahan eskalasi `admin`, canonical tenant-first lock ordering, `ON CONFLICT DO UPDATE` override izin, dan uji balapan konkuren nyata (`apps/api/tests/integration/test_team_lifecycle.py`).
- **E2E**: jalankan [UF-TEM-001](USER-FLOWS.md) dan [UF-TEM-002](USER-FLOWS.md) lewat dua suite: `apps/web/e2e/team.spec.ts` (stub `page.route` untuk `/bff/team/**` dan `/bff/workspaces/current` setelah login nyata) dan `apps/web/e2e/team-live.spec.ts` (tanpa stub terhadap Docker web, API, dan PostgreSQL nyata; mencakup 3 lensa: Average User, Nitpicky Techie termasuk keselarasan `TeamNav` `<= 1px`, CLS `< 0.05`, target sentuh `>= 24x24px`, dan Adversarial Hacker OWASP WSTG serta `aria-invalid` terlingkup per field).
- **Keamanan**: aktor tanpa izin atau tenant salah tidak mendapat data atau efek samping; pemanggil tanpa izin menerima `403` untuk `member_id` acak; replay idempotency memeriksa izin lebih dulu.
- **Performa**: uji beban `k6` (`K6-TEM-001`, `K6-TEM-002`) tetap berstatus `planned`.

Sumber skenario: [core.feature](bdd/core.feature).

## Bukti eksekusi Docker (`feat/fg33-task-tem-001-team`)

- `@oxii/api:format:check` (scoped FG-33): `16 files already formatted` (`ruff format --check` dan `prettier --check` pada seluruh file FG-33 lulus)
- `@oxii/api:lint`: `All checks passed!`
- `@oxii/web:lint` (scoped FG-33): `0 errors, 0 warnings` (full `@oxii/web:lint` pada `dd697fd`: `1 error, 2 warnings`, seluruhnya pra-ada di luar FG-33: `personalization-page.tsx:54`, `dashboard-page.tsx:201`, `bff-client.ts:40`)
- `@oxii/api:typecheck`: `Success: no issues found in 158 source files`
- OpenAPI sync (`bun run generate:api -- --verify`): `68 paths` sinkron (`182841 bytes`)
- Alembic head tunggal: `d9a3e7f12c40` (`down_revision = d17e59a1f4b8` di atas baseline `origin/master` `dd697fd`)
- `@oxii/web:test`: `46 passed (46)` berkas, `283 passed (283)` pengujian (pasca-perbaikan temuan hostile: `team-ui.test.tsx` `18/18`)
- `@oxii/api:test`: `313 passed, 114 deselected` (`15.57s`, pasca-perbaikan temuan hostile: `test_team_contract.py` `83/83`)
- `@oxii/api:test:integration`: `114 passed, 313 deselected` (`80.93s`, pasca-perbaikan temuan hostile: `test_team_lifecycle.py` `31/31`)
- `smoke`: `Smoke test passed: login, job completion, and events`
- `@oxii/web:test:e2e`: `team.spec.ts` + `team-live.spec.ts` `5 passed` (`20.0s`, termasuk scanner DOM `assertNoDomAnomalies` di `1440/1024/640/390px`); suite penuh pasca-rebase `25 passed, 6 failed` (seluruh 6 kegagalan berasal dari spek pra-ada `origin/master` `dd697fd` yang memakai `getByLabel('Sandi')` tanpa `{ exact: true }` terhadap tombol toggle sandi baru)
- QA Browser Chrome Langsung (hostile): 0 cacat P0/P1; `TabsList` bebas scrollbar di terang/gelap dan semua breakpoint (`scrollW: 406 === clientW: 406`, `scrollH: 34 === clientH: 34`), `TeamNav` selaras dengan `LandingHeader` root `/` (`72px` desktop / `64px` mobile), `/dashboard` tidak tersentuh, `visual_qa.mjs` keluar `0` dengan `anomalies: []`

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-TEM-001 | UT | US-TEM-001 | UF-TEM-001 | implemented |
| IT-TEM-001 | IT | US-TEM-001 | UF-TEM-001 | implemented |
| E2E-TEM-001 | E2E | US-TEM-001 | UF-TEM-001 | implemented |
| K6-TEM-001 | K6 | US-TEM-001 | UF-TEM-001 | planned |
| UT-TEM-002 | UT | US-TEM-002 | UF-TEM-002 | implemented |
| IT-TEM-002 | IT | US-TEM-002 | UF-TEM-002 | implemented |
| E2E-TEM-002 | E2E | US-TEM-002 | UF-TEM-002 | implemented |
| K6-TEM-002 | K6 | US-TEM-002 | UF-TEM-002 | planned |

Catatan keterbatasan: `apps/web/e2e/team.spec.ts` memvalidasi alur UI dengan stub BFF setelah login nyata, sedangkan `apps/web/e2e/team-live.spec.ts` berjalan tanpa stub terhadap Docker API dan PostgreSQL nyata. Header keamanan HTTP global (`apps/web/next.config.ts`), posisi `<Toaster>` global (`apps/web/src/app/layout.tsx`), token `--muted` terang (`apps/web/src/app/globals.css`), serta migrasi `app-nav.tsx` lintas fitur dikembalikan ke `master` agar cabang ini tetap strictly dalam lingkup Dev 1 FG-33 dan ditunda ke tugas rilis global PM. Error ESLint pra-ada pada `personalization-page.tsx:54` dan 6 spek E2E `origin/master` yang memakai `getByLabel('Sandi')` berada di luar lingkup FG-33. Pengiriman email undangan produksi (Resend) belum diaktifkan pada gelombang ini. Ambang performa `k6` ditetapkan setelah baseline beban terukur.
