# FG-02 · Rencana implementasi

Pendaftaran publik selalu USER. ADMIN diprovisikan secara internal.

- TASK-AUT-001 · D1 · akun menunggu verifikasi email
- TASK-AUT-002 · D1 · tautan sekali pakai dikirim ke alamat terverifikasi tanpa mengungkap apakah akun terdaftar
- TASK-AUT-003 · D1 · akun aktif setelah token sekali pakai yang cocok digunakan
- TASK-AUT-004 · D1 · sesi terpilih dicabut dan permintaan terlindungi berikutnya ditolak
- TASK-AUT-005 · D1 · akun tidak dapat masuk dan tindakan serta masa retensi dicatat
- TASK-AUT-006 · D1 · sesi web aktif untuk pengguna dan tenant yang sama dan audit login tercatat
- TASK-IDN-001 · D1 · ADMIN hanya melalui provisioning internal, anggota lama tanpa kepemilikan dikarantina
- TASK-SES-001 · D1 · Token lama ditolak dan seed berulang tidak membuat bisnis tambahan

## Metadata fitur

- Authentication and account lifecycle; domain AUT; fase P01; prioritas P0; release scope CORE.
- Spesifikasi DRAFT; implementasi TASK-AUT-001 berjalan pada branch `feat/fg02-task-aut-001-authentication` dengan perubahan yang belum di-commit; database dimigrasi lokal oleh migrasi `b7f1c4d92e30` pada working tree; pengujian sebagian dieksekusi (lihat [TEST-PLAN.md](TEST-PLAN.md)).
- Peran owner Backend Engineer. Dokumen ini mencatat story dan target branch; status di atas tidak menyatakan review selesai.

## Tujuan, pengguna, masalah, nilai

Pemilik usaha dapat mengelola identitas, sesi dan keamanan akun dengan hasil yang bisa dipulihkan. Aktor sasaran adalah pemilik dan pengguna akun. Nilai terperinci tercatat pada setiap story di bawah.

## Fungsi inti, lanjutan, dan tingkat lanjut

- CORE: mendaftarkan email dan sandi [CAP-AUT-001], Account registration [CAP-AUT-002], Email validation [CAP-AUT-003], Login [CAP-AUT-004], Logout [CAP-AUT-005], Email verification [CAP-AUT-006], Password recovery [CAP-AUT-007], Password reset [CAP-AUT-008], Account activation [CAP-AUT-009], Session management [CAP-AUT-010], Authentication error handling [CAP-AUT-011], Account settings [CAP-AUT-012], Account deactivation [CAP-AUT-013].
- EXTENDED: MFA [CAP-AUT-014], Session revocation [CAP-AUT-015], Account recovery [CAP-AUT-016], OAuth providers [CAP-AUT-017], Suspicious activity notifications [CAP-AUT-018], pending_verification [CAP-AUT-019], active [CAP-AUT-020], suspended [CAP-AUT-021], deactivated [CAP-AUT-022], deletion_pending [CAP-AUT-023].
- ADVANCED: tidak ada capability yang tercatat.
- EXPERIMENTAL: tidak ada capability yang tercatat.

## Prasyarat dan kondisi hasil

- Request login/registrasi memerlukan payload valid; kredensial tidak boleh muncul pada response atau log. Resource workspace memerlukan membership aktif, tetapi login tidak bergantung pada pemilihan tenant.
- Kondisi hasil berlaku hanya setelah acceptance tercapai; kredensial ditolak, token kedaluwarsa/terpakai, atau aktor tanpa izin tidak membuat perubahan parsial.
- Readiness edge dan contract dibaca dari `docs/registry/dependencies.json`.

## Titik masuk, alur dan pemulihan

- UI route /login dan API path /api/v1/auth/login sudah ada dan harus ditinjau sebelum perubahan. Existing implementation: apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/app/bff/auth/login/route.ts.
- Alur alternatif: email duplikat, identitas belum terverifikasi, token kedaluwarsa/terpakai, sesi dicabut, pembatasan percobaan, dan konflik penonaktifan akun.
- Kegagalan mengembalikan error envelope canonical tanpa efek parsial. Semantik retry eksplisit; enumerasi akun dan kebocoran kredensial ditolak.

## Izin, invariant dan state

- Validasi kredensial dan sesi di boundary; cabut hanya sesi milik aktor kecuali flow owner/admin yang berwenang menyatakan sebaliknya.
- Aturan: BR-AUT-001 sampai BR-AUT-006; seluruh state machine: SM-AUT-001, SM-AUT-002, SM-AUT-003, SM-AUT-004, SM-AUT-005.
- Gunakan hash kata sandi Argon2 dan penanganan JWT/sesi yang telah ada; jangan menyimpan kata sandi atau token dalam bentuk teks.

## Dependensi, data, contract

- Dependensi hard: tidak ada. Login tidak bergantung pada onboarding workspace.
- Entitas database: `users`. API contract: API-AUT-001, API-AUT-002, API-AUT-003, API-AUT-004, API-AUT-005, API-AUT-006. Event contract: EVT-AUT-001, EVT-AUT-002, EVT-AUT-003, EVT-AUT-004, EVT-AUT-005, EVT-AUT-006.
- Perubahan akun/sesi menggunakan scope tenant bila tenant sudah ada; gunakan transaksi dan migrasi Alembic hanya bila model data berubah.
- UI memakai `/login` dan login API yang sudah ada; jangan membuat modul auth atau route duplikat.

## Kerja paralel dan pembagian tanggung jawab

Registrasi, reset kata sandi, verifikasi email, login, pencabutan sesi dan penonaktifan akun dapat disiapkan pada branch task terpisah setelah contract/bentuk data dibekukan. Frontend dapat merapikan `/login` sementara Backend memiliki pemeriksaan auth, kredensial dan persistence. Setiap task tidak menunggu dependency tenant yang tidak digunakannya.

## Pengujian, keamanan, performa, observabilitas

- Skenario BDD: BDD-AUT-001 sampai BDD-AUT-015 sebagaimana tercatat saat ini di registry.
- Keamanan: cegah enumerasi akun; gunakan Argon2; uji masa berlaku/pencabutan sesi, rate limit, CSRF/BFF, redaksi, audit dan isolasi akun/tenant.
- Kasus K6 di registry masih rancangan; tetapkan beban login/registrasi, lockout akun dan target latency setelah baseline terukur.
- Gunakan request ID, kode error auth stabil dan audit keamanan; jangan mencatat email, kata sandi atau token.

## Acceptance fitur, DoR, DoD

Acceptance setiap story di bawah menjadi acuan. DoR memerlukan semantik error auth, credential/session contract, perlindungan abuse, owner, test dan rollback ditinjau. DoD memerlukan test Docker dan check yang berlaku, OpenAPI sync bila relevan serta evidence. Lihat `docs/10-project-management/DEFINITION-OF-READY.md` dan `DEFINITION-OF-DONE.md`.

## Implementation task plans

### TASK-AUT-001 — mendaftarkan email dan sandi

**Metadata.** US-AUT-001; prioritas P0; 5 relative points; Backend Engineer; IN_REVIEW pada working tree branch `feat/fg02-task-aut-001-authentication` (belum di-commit); sprint P1-02; branch target feat/fg02-task-aut-001-authentication.
**Tujuan/nilai bisnis.** mendaftarkan email dan sandi; akun menunggu verifikasi email.
**Dependensi.** tidak ada; no tenant workspace dependency for login.
**Status pekerjaan.** Branch sudah ada. Working tree memuat registrasi `POST /api/v1/authentication/requests`, migrasi `b7f1c4d92e30`, serta fondasi bersama untuk verifikasi email, reset kata sandi, pencabutan sesi, daftar sesi, dan penonaktifan akun. Fondasi itu dipakai story TASK-AUT-002 sampai TASK-AUT-006, tetapi kelima story itu masih menunggu review terpisah. Bukti eksekusi tercatat pada [TEST-PLAN.md](TEST-PLAN.md); OpenAPI telah diverifikasi, commit dan review PM masih terbuka.
**Spesifikasi dan file untuk diperiksa.** 04-features/FG-02-authentication/README.md; existing apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/auth/hooks/use-auth.ts, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/app/bff/auth/login/route.ts, apps/api/tests/unit/test_api.py and apps/web/src/lib/auth/session-token.test.ts, apps/web/src/lib/auth/route-guard.test.ts if present. Existing route/service should be extended in place.
**Kandidat file mendatang.** Prefer the existing auth module and login UI/BFF route. Add an auth module/schema/migration only if DATA-MODEL and API contract require it; do not create modules/aut or a duplicate /login route.
**Database dan aturan.** users and session/account lifecycle; BR-AUT-001, BR-AUT-002, BR-AUT-003, BR-AUT-004, BR-AUT-005, BR-AUT-006; schema changes via Alembic.
**Acceptance.** US-AUT-001 diterima bila USER dapat mendaftarkan email dan sandi dan sistem membuktikan akun menunggu verifikasi email. Jika email sudah terdaftar, tidak ada efek parsial. Aktor/tenant tanpa izin ditolak; retry dengan ID sama tidak menggandakan efek.
**BDD/pengujian.** BDD-AUT-001, BDD-AUT-002, BDD-AUT-003, BDD-AUT-004; UT-AUT-001, IT-AUT-001, E2E-AUT-001, K6-AUT-001.
**Urutan implementasi.** Gunakan checklist bersama: lock contract; add failing negative test; validate boundary; update existing auth path; check error and retry behavior; run Docker tests.
**Perintah verifikasi.** Jalankan command yang relevan dalam Docker. E2E memakai service e2e pada testing profile. Perintah terpisah dicantumkan pada rujukan di bawah.
**Rollback/bukti.** Stop the affected auth path on failure; restore app revision. Migration rollback only if data-safe. Record actual output, denied/success observation, OpenAPI diff, session/credential proof, reviewer and residual risk.

### TASK-AUT-002 — meminta reset kata sandi

**Metadata.** US-AUT-002; prioritas P0; 3 relative points; Backend Engineer; IN_PROGRESS pada branch bersama TASK-AUT-001; sprint P1-02; branch target feat/fg02-task-aut-002-request-a-password-reset.
**Tujuan/nilai bisnis.** meminta reset kata sandi; tautan sekali pakai dikirim ke alamat terverifikasi tanpa mengungkap apakah akun terdaftar.
**Dependensi.** tidak ada; no tenant workspace dependency for login.
**Spesifikasi dan file untuk diperiksa.** 04-features/FG-02-authentication/USER-FLOWS.md; existing apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/auth/hooks/use-auth.ts, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/app/bff/auth/login/route.ts, apps/api/tests/unit/test_api.py and apps/web/src/lib/auth/session-token.test.ts, apps/web/src/lib/auth/route-guard.test.ts if present. Existing route/service should be extended in place.
**Kandidat file mendatang.** Prefer the existing auth module and login UI/BFF route. Add an auth module/schema/migration only if DATA-MODEL and API contract require it; do not create modules/aut or a duplicate /login route.
**Database dan aturan.** users and session/account lifecycle; BR-AUT-001, BR-AUT-002, BR-AUT-003, BR-AUT-004, BR-AUT-005, BR-AUT-006; schema changes via Alembic.
**Acceptance.** UF-AUT-002 terpenuhi bila USER dapat meminta reset kata sandi dan hasilnya tautan sekali pakai dikirim ke alamat terverifikasi tanpa mengungkap apakah akun terdaftar. Jika alamat belum terverifikasi atau batas permintaan tercapai, state tetap utuh; operasi mematuhi scope dan tidak menggandakan efek.
**BDD/pengujian.** BDD-AUT-005, BDD-AUT-006; UT-AUT-002, IT-AUT-002, E2E-AUT-002, K6-AUT-002.
**Urutan implementasi.** Gunakan checklist bersama: lock contract; add failing negative test; validate boundary; update existing auth path; check error and retry behavior; run Docker tests.
**Perintah verifikasi.** Jalankan command yang relevan dalam Docker. E2E memakai service e2e pada testing profile. Perintah terpisah dicantumkan pada rujukan di bawah.
**Rollback/bukti.** Stop the affected auth path on failure; restore app revision. Migration rollback only if data-safe. Record actual output, denied/success observation, OpenAPI diff, session/credential proof, reviewer and residual risk.

### TASK-AUT-003 — memverifikasi alamat email

**Metadata.** US-AUT-003; prioritas P0; 3 relative points; Backend Engineer; IN_PROGRESS pada branch bersama TASK-AUT-001; sprint P1-03; branch target feat/fg02-task-aut-003-email-verification.
**Tujuan/nilai bisnis.** memverifikasi alamat email; akun aktif setelah token sekali pakai yang cocok digunakan.
**Dependensi.** tidak ada; no tenant workspace dependency for login.
**Spesifikasi dan file untuk diperiksa.** 04-features/FG-02-authentication/USER-FLOWS.md; existing apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/auth/hooks/use-auth.ts, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/app/bff/auth/login/route.ts, apps/api/tests/unit/test_api.py and apps/web/src/lib/auth/session-token.test.ts, apps/web/src/lib/auth/route-guard.test.ts if present. Existing route/service should be extended in place.
**Kandidat file mendatang.** Prefer the existing auth module and login UI/BFF route. Add an auth module/schema/migration only if DATA-MODEL and API contract require it; do not create modules/aut or a duplicate /login route.
**Database dan aturan.** users and session/account lifecycle; BR-AUT-001, BR-AUT-002, BR-AUT-003, BR-AUT-004, BR-AUT-005, BR-AUT-006; schema changes via Alembic.
**Acceptance.** REQ-AUT-003 terpenuhi bila USER dapat memverifikasi alamat email dan hasilnya akun aktif setelah token sekali pakai yang cocok digunakan. Bila token kedaluwarsa, sudah dipakai, atau tidak cocok, kondisi sebelum operasi tetap utuh dan tidak ada efek ganda.
**BDD/pengujian.** BDD-AUT-007, BDD-AUT-008; UT-AUT-003, IT-AUT-003, E2E-AUT-003, K6-AUT-003.
**Urutan implementasi.** Gunakan checklist bersama: lock contract; add failing negative test; validate boundary; update existing auth path; check error and retry behavior; run Docker tests.
**Perintah verifikasi.** Jalankan command yang relevan dalam Docker. E2E memakai service e2e pada testing profile. Perintah terpisah dicantumkan pada rujukan di bawah.
**Rollback/bukti.** Stop the affected auth path on failure; restore app revision. Migration rollback only if data-safe. Record actual output, denied/success observation, OpenAPI diff, session/credential proof, reviewer and residual risk.

### TASK-AUT-004 — mengakhiri sesi akun

**Metadata.** US-AUT-004; prioritas P0; 3 relative points; Backend Engineer; IN_PROGRESS pada branch bersama TASK-AUT-001; sprint P1-04; branch target feat/fg02-task-aut-004-session-revocation.
**Tujuan/nilai bisnis.** mengakhiri sesi akun; sesi terpilih dicabut dan permintaan terlindungi berikutnya ditolak.
**Dependensi.** tidak ada; no tenant workspace dependency for login.
**Spesifikasi dan file untuk diperiksa.** 04-features/FG-02-authentication/USER-FLOWS.md; existing apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/auth/hooks/use-auth.ts, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/app/bff/auth/login/route.ts, apps/api/tests/unit/test_api.py and apps/web/src/lib/auth/session-token.test.ts, apps/web/src/lib/auth/route-guard.test.ts if present. Existing route/service should be extended in place.
**Kandidat file mendatang.** Prefer the existing auth module and login UI/BFF route. Add an auth module/schema/migration only if DATA-MODEL and API contract require it; do not create modules/aut or a duplicate /login route.
**Database dan aturan.** users and session/account lifecycle; BR-AUT-001, BR-AUT-002, BR-AUT-003, BR-AUT-004, BR-AUT-005, BR-AUT-006; schema changes via Alembic.
**Acceptance.** REQ-AUT-004 terpenuhi bila USER dapat mengakhiri sesi akun dan hasilnya sesi terpilih dicabut dan permintaan terlindungi berikutnya ditolak. Bila sesi sudah dicabut atau bukan milik aktor, kondisi sebelum operasi tetap utuh dan tidak ada efek ganda.
**BDD/pengujian.** BDD-AUT-009, BDD-AUT-010; UT-AUT-004, IT-AUT-004, E2E-AUT-004, K6-AUT-004.
**Urutan implementasi.** Gunakan checklist bersama: lock contract; add failing negative test; validate boundary; update existing auth path; check error and retry behavior; run Docker tests.
**Perintah verifikasi.** Jalankan command yang relevan dalam Docker. E2E memakai service e2e pada testing profile. Perintah terpisah dicantumkan pada rujukan di bawah.
**Rollback/bukti.** Stop the affected auth path on failure; restore app revision. Migration rollback only if data-safe. Record actual output, denied/success observation, OpenAPI diff, session/credential proof, reviewer and residual risk.

### TASK-AUT-005 — menonaktifkan akun secara aman

**Metadata.** US-AUT-005; prioritas P0; 3 relative points; Backend Engineer; IN_PROGRESS pada branch bersama TASK-AUT-001; sprint P1-05; branch target feat/fg02-task-aut-005-account-deactivation.
**Tujuan/nilai bisnis.** menonaktifkan akun secara aman; akun tidak dapat masuk dan tindakan serta masa retensi dicatat.
**Dependensi.** tidak ada; no tenant workspace dependency for login.
**Spesifikasi dan file untuk diperiksa.** 04-features/FG-02-authentication/USER-FLOWS.md; existing apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/auth/hooks/use-auth.ts, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/app/bff/auth/login/route.ts, apps/api/tests/unit/test_api.py and apps/web/src/lib/auth/session-token.test.ts, apps/web/src/lib/auth/route-guard.test.ts if present. Existing route/service should be extended in place.
**Kandidat file mendatang.** Prefer the existing auth module and login UI/BFF route. Add an auth module/schema/migration only if DATA-MODEL and API contract require it; do not create modules/aut or a duplicate /login route.
**Database dan aturan.** users and session/account lifecycle; BR-AUT-001, BR-AUT-002, BR-AUT-003, BR-AUT-004, BR-AUT-005, BR-AUT-006; schema changes via Alembic.
**Acceptance.** REQ-AUT-005 terpenuhi bila USER dapat menonaktifkan akun secara aman dan hasilnya akun tidak dapat masuk dan tindakan serta masa retensi dicatat. Bila konfirmasi penonaktifan kedaluwarsa, kondisi sebelum operasi tetap utuh dan tidak ada efek ganda.
**BDD/pengujian.** BDD-AUT-011, BDD-AUT-012; UT-AUT-005, IT-AUT-005, E2E-AUT-005, K6-AUT-005.
**Urutan implementasi.** Gunakan checklist bersama: lock contract; add failing negative test; validate boundary; update existing auth path; check error and retry behavior; run Docker tests.
**Perintah verifikasi.** Jalankan command yang relevan dalam Docker. E2E memakai service e2e pada testing profile. Perintah terpisah dicantumkan pada rujukan di bawah.
**Rollback/bukti.** Stop the affected auth path on failure; restore app revision. Migration rollback only if data-safe. Record actual output, denied/success observation, OpenAPI diff, session/credential proof, reviewer and residual risk.

### TASK-AUT-006 — masuk dengan email dan sandi

**Metadata.** US-AUT-006; prioritas P0; 3 relative points; Backend Engineer; IN_PROGRESS pada branch bersama TASK-AUT-001; sprint P1-06; branch target feat/fg02-task-aut-006-login.
**Tujuan/nilai bisnis.** masuk dengan email dan sandi; sesi web aktif untuk pengguna dan tenant yang sama dan audit login tercatat.
**Dependensi.** tidak ada; no tenant workspace dependency for login.
**Spesifikasi dan file untuk diperiksa.** 04-features/FG-02-authentication/USER-FLOWS.md; existing apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/auth/hooks/use-auth.ts, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/app/bff/auth/login/route.ts, apps/api/tests/unit/test_api.py and apps/web/src/lib/auth/session-token.test.ts, apps/web/src/lib/auth/route-guard.test.ts if present. Existing route/service should be extended in place.
**Kandidat file mendatang.** Prefer the existing auth module and login UI/BFF route. Add an auth module/schema/migration only if DATA-MODEL and API contract require it; do not create modules/aut or a duplicate /login route.
**Database dan aturan.** users and session/account lifecycle; BR-AUT-001, BR-AUT-002, BR-AUT-003, BR-AUT-004, BR-AUT-005, BR-AUT-006; schema changes via Alembic.
**Acceptance.** REQ-AUT-006 terpenuhi bila pemilik dengan kredensial valid menerima sesi web untuk pengguna dan tenant aktif yang sama dan audit login tercatat. Kredensial salah atau akun/tenant tidak aktif menerima respons generik tanpa sesi dan tanpa petunjuk keberadaan akun.
**BDD/pengujian.** BDD-AUT-013, BDD-AUT-014, BDD-AUT-015; UT-AUT-006, IT-AUT-006, E2E-AUT-006, K6-AUT-006.
**Urutan implementasi.** Gunakan checklist bersama: lock contract; add failing negative test; validate boundary; update existing auth path; check error and retry behavior; run Docker tests.
**Perintah verifikasi.** Jalankan command yang relevan dalam Docker. E2E memakai service e2e pada testing profile. Perintah terpisah dicantumkan pada rujukan di bawah.
**Rollback/bukti.** Stop the affected auth path on failure; restore app revision. Migration rollback only if data-safe. Record actual output, denied/success observation, OpenAPI diff, session/credential proof, reviewer and residual risk.

## Checklist implementasi bersama

- [ ] Review current auth files and route before changing behavior.
- [ ] Verify story DoR and create one branch after approval.
- [ ] Add a failing behavior test for the story's negative case.
- [ ] Implement only its agreed authentication behavior without a duplicate module.
- [ ] Run affected tests and required Docker checks; verify secret redaction and retry behavior.
- [ ] Sync contracts, docs, registry and evidence; prepare manager review.

Checklist tetap terbuka sampai perubahan dicatat dalam commit oleh pemilik dan bukti per cerita ditinjau. [Rencana pengujian](TEST-PLAN.md) mencatat pemeriksaan pada branch bersama.

- TASK-IDN-001 · D1 · Registrasi USER dan migrasi peran · `feat/fg02-task-idn-001-identity`

- TASK-SES-001 · D1 · Migrasi sesi dan seed dua akun · `feat/fg02-task-ses-001-sessions`
