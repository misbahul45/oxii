# Status saat ini

## Prioritas SaaS dua peran

Ikuti [alokasi aktif](../10-project-management/MASTER-TASK-ALLOCATION.md) dan [papan proyek](../10-project-management/PROJECT-BOARD.md). D1 menyiapkan identitas, bisnis dan konfirmasi USER. D3 menyiapkan langganan dan ADMIN. D2 menangani operasi bisnis. PM memvalidasi konteks agen lalu mengintegrasikan fitur AI setelah kontrak tersedia. Pensiunkan pemilihan workspace dan kolaborasi tim.

## Riwayat sebelum migrasi


**Fase 0 menunggu keputusan Project Manager.** [Tinjauan fondasi](../15-handoff/FOUNDATION-REVIEW.md) mencatat hasil teknis, pemilik risiko dan keputusan yang diperlukan. [Registri fitur](../registry/features.json) tetap menjadi sumber status resmi.

## Database

Head Alembic pada baseline `origin/master` (`dd697fd`) adalah `d17e59a1f4b8` (`FG-26`). Pada cabang kerja `feat/fg33-task-tem-001-team`, migrasi FG-33 `d9a3e7f12c40` dirantai linear di atas `d17e59a1f4b8` (head tunggal `d9a3e7f12c40`, tanpa RLS menjaga baseline fondasi). PostgreSQL Docker terukur pada `d9a3e7f12c40`. [Hasil verifikasi database Fase 0](../06-database/DATABASE-VERIFICATION.md) mencatat pemeriksaan fondasi pada revisi yang sudah diterapkan.

Tenant berasal dari sesi terverifikasi. Operasi workspace memakai konteks transaksi. Role aplikasi lokal dapat melewati RLS. Verifikasi role terbatas pada jalur runtime produksi masih terbuka.

## Status aplikasi dan penugasan

FG-02 dan FG-04 berstatus `IN_REVIEW` di registri fitur. Implementasi FG-04 untuk `TASK-WSP-001` dan `TASK-WSP-002` ada di commit `c398eeb`, dan `FG-26` ada di `dd697fd`. FG-33 (`TASK-TEM-001`, `TASK-TEM-002`) berada di cabang `feat/fg33-task-tem-001-team` di atas `dd697fd` (belum di-commit, belum di-push, dan tidak digabung ke `master`) dengan OpenAPI `68 paths` (`182841 bytes`), `TeamNav` terlingkup `/team/**` (8 tautan termasuk `Knowledge`) yang selaras dengan `LandingHeader` root `/`, perbaikan scrollbar `<TabsList>` + grid 2×2 mobile, `MobileInvitationCard`, guard `jobs:write` untuk pengalihan pekerjaan, penguncian server-side `team:manage_permissions`, `list_members` menerima `team:manage_members`, penanganan `permissionsQuery.error`, dan kontras WCAG 2.2 AA lokal. [Papan proyek](../10-project-management/PROJECT-BOARD.md) mencatat alokasi, kode lokal, bukti uji, dan pekerjaan per PIC.

Item tertunda/di luar ruang lingkup Dev 1 FG-33:
- File global yang dikembalikan ke `master`: header keamanan HTTP di `apps/web/next.config.ts`, posisi `<Toaster>` di `apps/web/src/app/layout.tsx`, token `--muted` terang di `apps/web/src/app/globals.css`, dan migrasi `app-nav.tsx` lintas rute.
- Regresi pra-ada pada `origin/master` (`dd697fd`): error ESLint di `apps/web/src/features/personalization/components/personalization-page.tsx:54`, 31 file belum terformat, dan 6 spek E2E (`account-security.spec.ts`, `development.spec.ts`, `workspace.spec.ts`) yang memakai `getByLabel('Sandi')` tanpa `{ exact: true }`.
- Non-RLS pada tabel `team_*`, email produksi Resend, `K6-TEM-001`/`K6-TEM-002`, serta format cookie `oxs1` pra-ada tetap menjadi item lanjutan.

## Verifikasi terbaru

[Laporan pengujian](../15-handoff/VERIFICATION-REPORT.md) mencatat pemeriksaan Docker, OpenAPI dan pengujian negatif registri. Hasil lama berada di bagian riwayat.

## Langkah berikut

PM meninjau [gerbang Fase 0](../09-implementation/phases/0.md). Gunakan [Definition of Ready](../10-project-management/DEFINITION-OF-READY.md) sebelum membuka tugas fase berikutnya.
