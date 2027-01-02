# Status saat ini

## Aktivasi langsung sementara

Pendaftaran USER baru langsung mengaktifkan akun, bisnis dan keanggotaan dalam satu transaksi. Pengguna masuk dengan sandi yang baru dibuat. Pendaftaran ulang tidak mengubah akun lama. Verifikasi email manual dan pemulihan sandi ditunda untuk tahap ini. [Panduan tahap aktivasi](../DEPLOYMENT.md#aktivasi-langsung-sementara).

[Penerimaan lokal lintas PIC](ALL-PICS-ACCEPTANCE.md) mencakup 96 tugas aktif berstatus `VERIFIED`. PM menangani 20, D1 21, D2 36 dan D3 19. Lima tugas pensiun tetap di luar perhitungan. Status ini tidak mencakup validasi pembayaran, OAuth dan pengiriman surel pada penyedia produksi.

Sebanyak 20 tugas PM berstatus `VERIFIED`. [Bukti V5](PM-EVIDENCE-V5.md) mencatat cakupan pengujian, integrasi Flaz dan batas rilis. Status ini berlaku untuk kriteria tugas PM. Pekerjaan D1, D2 dan D3 mengikuti registri masing-masing.

## Prioritas SaaS dua peran

Ikuti [alokasi aktif](../10-project-management/MASTER-TASK-ALLOCATION.md) dan [papan proyek](../10-project-management/PROJECT-BOARD.md). D1 menyiapkan identitas, bisnis dan konfirmasi USER. D3 menyiapkan langganan dan ADMIN. D2 menangani operasi bisnis. PM memvalidasi konteks agen lalu mengintegrasikan fitur AI setelah kontrak tersedia. Pensiunkan pemilihan workspace dan kolaborasi tim.

## Riwayat sebelum migrasi


**Fase 0 menunggu keputusan Project Manager.** [Tinjauan fondasi](../15-handoff/FOUNDATION-REVIEW.md) mencatat hasil teknis, pemilik risiko dan keputusan yang diperlukan. [Registri fitur](../registry/features.json) tetap menjadi sumber status resmi.

## Database

Head Alembic pada baseline `origin/master` (`dd697fd`) adalah `d17e59a1f4b8` (`FG-26`). Pada cabang kerja `feat/fg33-task-tem-001-team`, migrasi FG-33 `d9a3e7f12c40` dirantai linear di atas `d17e59a1f4b8` (head tunggal `d9a3e7f12c40`, tanpa RLS menjaga baseline fondasi). PostgreSQL Docker terukur pada `d9a3e7f12c40`. [Hasil verifikasi database Fase 0](../06-database/DATABASE-VERIFICATION.md) mencatat pemeriksaan fondasi pada revisi yang sudah diterapkan.

Tenant berasal dari sesi terverifikasi. Operasi workspace memakai konteks transaksi. Role aplikasi lokal dapat melewati RLS. Verifikasi role terbatas pada jalur runtime produksi masih terbuka.

## Status aplikasi dan penugasan

## Riwayat sebelum penerimaan lintas PIC

FG-04 (`TASK-BIZ-001`, `TASK-PRF-001`, `TASK-ISO-001`) selesai diimplementasikan dan ditinjau ulang pada cabang `feat/fg04-task-biz-001-business` di atas `origin/master` (`c737181`), belum di-commit dan belum di-push (menunggu pemilik repo & review PM):
- Skema aditif `S2` (`f6a8d3e21b40` di atas `e4b7c2d91f30`): `business_ownerships` (`UNIQUE(owner_user_id)`) dan `business_ownership_conflicts` menjaga `enabled_rls == 17` dan lulus uji `NOBYPASSRLS` 17 tabel + `WITH CHECK` + round-trip Alembic.
- Hardening keamanan ADR-008: seluruh mutasi (`update_current_workspace`, `create_branch`, `update_branch`, `archive_current_workspace`, `provision_or_resolve_business`, `save_profile`, `run_isolation_audit`) menjalankan `classify_and_sync_ownership` sebelum replay idempotensi, menolak `ADMIN` huruf besar (`403`), mencegah klaim preemption user tanpa membership, menangani race lintas user dengan `403`, dan menyertakan `Cache-Control: no-store` pada 6 endpoint bisnis.
- UI `Bisnis Saya` (`apps/web/src/features/workspace/components/workspace-page.tsx`): state loading/error eksplisit pada tab `Isolasi & Keamanan`, override lokal footer dialog netral, tab `sm:self-start`, kontras border WCAG 2.2 AA `>= 3:1`, label Bahasa Indonesia tanpa jargon `CONFIRMED`/`onboarding`/`RLS`/`tenant`, grid KPI 2×2 mobile, serta penghapusan `workspace-switch-page.tsx`.
- Bukti Docker: backend `81/81` pytest + `ruff` + `mypy --strict`, OpenAPI `78/78` exact match, Vitest `24/24`, ESLint `0/0`, Playwright `e2e/workspace.spec.ts` `4/4` (`21.0s`), dan 4/4 stakeholder `VERDICT: APPROVE` (UI/UX `8.89/10`). Live Chrome QA tertahan (`DevToolsActivePort` tidak tersedia).

Handoff koordinasi PM (berkas global di luar ruang lingkup D1 FG-04):
- Router global `apps/api/main.py` (+2 baris mount `business_router`) dan artefak kontrak hasil generator (`packages/contracts/openapi.json`, `packages/api-client/src/generated/oxii.ts`).
- Pensiun endpoint FG-33 `/api/v1/team/*` (`apps/api/oxii/api/team_router.py`, `apps/api/oxii/modules/team/service.py`).
- Shell & UI global: `apps/web/src/components/workspace-shell.tsx` (label `Ruang usaha` vs `Bisnis Saya`, ikon `ChevronDown`/`ChevronsUpDown`), `apps/web/src/components/ui/dialog.tsx` (scrim `bg-black/10`, `sr-only` `Close`), `apps/web/src/components/ui/sheet.tsx` (posisi tombol `X`, `sr-only` `Close`), `apps/web/src/app/globals.css` (`:root --muted: #fffcc8`), serta `apps/web/src/providers/query-provider.tsx` (overlay dev `ReactQueryDevtools`).
- Error TypeScript pra-ada pada `origin/master` (`c737181`): `apps/web/src/features/copilot/components/approval-cards.test.tsx:56`.

FG-02 dan FG-04 sudah terverifikasi secara lokal. FG-33 (`TASK-TEM-001`, `TASK-TEM-002`) dan bagian awal FG-36 (`feat/fg36-task-sec-001-settings-security`) sebelumnya telah digabung pada baseline `master` sebelum pivot `c737181`. [Papan proyek](../10-project-management/PROJECT-BOARD.md) mencatat alokasi, kode lokal, bukti uji, dan pekerjaan per PIC.

Item tertunda/di luar ruang lingkup Dev 1 FG-33:
- File global yang dikembalikan ke `master`: header keamanan HTTP di `apps/web/next.config.ts`, posisi `<Toaster>` di `apps/web/src/app/layout.tsx`, token `--muted` terang di `apps/web/src/app/globals.css`, dan migrasi `app-nav.tsx` lintas rute.
- Regresi pra-ada pada `origin/master` (`dd697fd`): error ESLint di `apps/web/src/features/personalization/components/personalization-page.tsx:54`, 31 file belum terformat, dan 6 spek E2E (`account-security.spec.ts`, `development.spec.ts`, `workspace.spec.ts`) yang memakai `getByLabel('Sandi')` tanpa `{ exact: true }`.
- Non-RLS pada tabel `team_*`, email produksi Resend, `K6-TEM-001`/`K6-TEM-002`, serta format cookie `oxs1` pra-ada tetap menjadi item lanjutan.

## Verifikasi terbaru

[Laporan pengujian](../15-handoff/VERIFICATION-REPORT.md) mencatat pemeriksaan Docker, OpenAPI dan pengujian negatif registri. Hasil lama berada di bagian riwayat.

## Langkah berikut

PM meninjau [gerbang Fase 0](../09-implementation/phases/0.md). Gunakan [Definition of Ready](../10-project-management/DEFINITION-OF-READY.md) sebelum membuka tugas fase berikutnya.
