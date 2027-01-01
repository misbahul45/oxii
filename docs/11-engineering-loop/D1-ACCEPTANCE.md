# D1 · Laporan penerimaan 21 tugas aktif

Cakupan: seluruh 21 tugas aktif D1 pada `docs/registry/implementation-tasks.json` (FG-02, FG-03, FG-04, FG-22, FG-34, FG-35, FG-36) yang masih berstatus `IN_REVIEW`. Pemeriksaan dilakukan dengan membandingkan kriteria penerimaan tiap tugas against kode modul D1 dan bukti pengujian yang sudah ada, lalu menjalankan ulang pengujian bertarget di dalam container Docker. Perubahan pada pass ini terbatas pada modul D1 dan berkas pengujiannya; tidak ada perubahan pada registri, berkas bersama, branch, maupun penulisan git.

## Ringkasan hasil

| Kelompok | Tugas | Status penerimaan | Bukti utama |
|---|---|---|---|
| FG-02 auth | TASK-AUT-001..006, TASK-IDN-001, TASK-SES-001 | Diterima, 3 uji regresi baru ditambahkan | `test_auth_lifecycle.py` (20), `test_auth_delivery_regressions.py` (15), `test_auth_session_listing.py` (7), `test_seed_demo.py`, `test_workspace_seed.py`, `test_platform_separation.py` (2) |
| FG-03 onboarding | TASK-ONB-001, TASK-ONB-002 | Diterima, 1 uji regresi baru | `test_onboarding.py` (5) |
| FG-04 workspace | TASK-BIZ-001, TASK-PRF-001, TASK-ISO-001 | Diterima | `test_business_two_role.py` (15), `test_workspace_http.py` (3), `test_workspace_lifecycle.py` (11), `test_workspace.py`, web `business-two-role.test.tsx` (25) |
| FG-22 approval | TASK-APR-001, TASK-APR-002 | Diterima, 1 uji regresi baru | `test_approval.py` (8), `test_decisions_http.py`, `test_price_execution.py` (8) |
| FG-34 automation-policy | TASK-POL-001, TASK-POL-002 | Diterima | `test_automation_policy.py` (8) |
| FG-35 notifications | TASK-NTF-001, TASK-NTF-002 | Diterima | `test_notifications.py` (5), `test_fg35_notifications.py` (6) |
| FG-36 settings-security | TASK-SEC-001, TASK-SEC-002 | Diterima | `test_settings_security.py` (17) |

Seluruh pengujian integrasi API di atas lulus (`uv run --locked pytest`, dijalankan dengan `docker exec -w /workspace/apps/api oxii-d3-api ...`), termasuk 3 uji regresi baru pada pass ini. Pengujian unit API terfilter untuk modul D1 (341 uji: decision, onboarding, approval, automation, notification, settings, auth, session, workspace, business, consent) seluruhnya lulus. Pengujian web Vitest untuk fitur D1 (`onboarding`, `approval`, `automation-policy`, `workspace`, `decisions`, `notifications`, `settings-security`, `auth`) lulus: 61 + 106 uji.

## Perubahan pada pass ini

Tidak ada cacat perilaku baru yang ditemukan pada audit kode; perilaku yang diperiksa sudah sesuai kriteria. Pass ini menambahkan tiga uji regresi untuk mengunci klausa prioritas yang sebelumnya tidak tercakup eksplisit:

1. `apps/api/tests/integration/test_onboarding.py` · `test_onb_002_draft_rejects_invalid_target_without_partial_effect` — draf onboarding menolak target omzet negatif/non-numerik/berformat salah dengan 422 sebelum commit; profil, versi, audit, dan catatan idempotensi tetap utuh (BR-ONB-002).
2. `apps/api/tests/integration/test_approval.py` · `test_bdd_apr_001_version_changed_during_review_has_no_partial_effect` — keputusan dengan `expected_version` basi setelah versi berubah menghasilkan 409 `VERSION_CONFLICT` tanpa efek parsial: tepat satu baris keputusan, status dan versi usulan tidak berubah untuk usulan lain yang masih pending (US-APR-001).
3. `apps/api/tests/integration/test_auth_session_listing.py` · `test_rejects_an_expired_session_token` — token JWT yang masih valid ditolak 401 bila sesi di basis data sudah kedaluwarsa, dan sesi itu tidak tampil pada daftar (akses basi/stale access).

## Bukti per tugas

### FG-02 · autentikasi (8 tugas)

- **TASK-AUT-001 (registrasi)**: `test_registration_creates_pending_tenant_and_user`, `test_registration_replay_returns_one_effect`, `test_registration_rejects_reused_key_with_different_content`, `test_duplicate_registration_stays_generic_and_creates_no_second_account` — akun menunggu verifikasi, email terdaftar tidak menimbulkan efek parsial, retry dengan ID sama tidak menggandakan. Kontrak: `test_auth_contract.py`.
- **TASK-AUT-002 (reset sandi)**: `test_password_reset_is_generic_for_unknown_address`, `test_password_reset_skips_unverified_address`, `test_password_reset_changes_password_and_revokes_sessions`, `test_password_reset_confirm_rejects_unknown_token`; pengiriman: `test_retry_never_sends_a_revoked/expired/consumed_token`, respons generik di `test_auth_delivery_regressions.py` — tautan sekali pakai, tanpa membocorkan keberadaan akun, sesi lama dicabut saat sandi berubah.
- **TASK-AUT-003 (verifikasi email)**: `test_verify_activates_owner_and_tenant_once`, `test_verify_rejects_unknown_token_without_changes`, `test_verify_rejects_expired_token` — token sekali pakai; token kedaluwarsa/salah tidak mengubah state.
- **TASK-AUT-004 (akhiri sesi)**: `test_session_revoke_blocks_protected_requests`, `test_logout_revokes_current_session`, `test_revoking_an_unlisted_session_removes_it_from_the_list`, `test_rejects_a_revoked_or_foreign_session_token`, dan uji baru `test_rejects_an_expired_session_token` — pencabutan memblokir permintaan terlindungi berikutnya.
- **TASK-AUT-005 (nonaktifkan akun)**: `test_deactivation_blocked_for_sole_owner`, `test_deactivation_blocks_login_and_records_retention` — pemilik tunggal ditolak, login diblokir, retensi dicatat.
- **TASK-AUT-006 (login)**: `test_pending_account_cannot_login`, kredensial salah mengembalikan 401 generik tanpa petunjuk keberadaan akun; sesi hanya untuk tenant aktif (`test_verified_signup_keeps_user_role_and_resolves_one_business`).
- **TASK-IDN-001 (peran)**: `test_registration_rejects_admin_role` — ADMIN hanya melalui provisioning internal (`provision_local_account`); `test_platform_separation.py` membuktikan isolasi platform tenant.
- **TASK-SES-001 (sesi/seed)**: `test_seed_demo.py` dan `test_workspace_seed.py` — seed berulang tidak membuat bisnis tambahan; token lama ditolak (sesi kedaluwarsa/dicabut/asing → 401, termasuk uji baru); `test_platform_sessions_are_isolated_and_revocable` membuktikan seed dua akun idempoten (`asyncio.run(seed())` mengembalikan ID yang sama).

### FG-03 · onboarding (2 tugas)

- **TASK-ONB-001**: `test_onb_001_confirmation_preserves_profile_and_replay_returns_original_version` — konfirmasi menyimpan jawaban pada versi yang diperiksa (409 `VERSION_CONFLICT` bila versi basi), target negatif ditolak 422 tanpa mengubah profil, replay mengembalikan versi asli.
- **TASK-ONB-002**: `test_onb_002_manual_draft_readback_replay_and_atomic_rejection` (draf tersimpan, baca ulang cocok, lokasi kosong ditolak 422 tanpa efek parsial), `test_onb_same_key_concurrent_retry_has_one_effect` (8 konkurensi → satu efek), `test_onb_owner_only_rejection_does_not_change_owner_record` (403 untuk non-pemilik), dan uji baru `test_onb_002_draft_rejects_invalid_target_without_partial_effect`. Mesin status `confirmed → draft` saat draf disimpan manual sesuai `docs/04-features/FG-03-onboarding/STATE-MACHINES.md`.

### FG-04 · workspace/bisnis (3 tugas)

- **TASK-BIZ-001**: `test_bdd_biz_001_http_concurrent_unprovisioned_creates_single_business`, `test_bdd_biz_001_http_concurrency_idempotency_and_cross_account_isolation` — dua registrasi serentak menghasilkan satu bisnis, akses silang ditolak.
- **TASK-PRF-001**: `test_bdd_prf_001_profile_sync_partial_update_retired_endpoints_and_audit`; web `business-two-role.test.tsx` — profil tanpa pemilih slug, rute lama mengembalikan 410.
- **TASK-ISO-001**: `test_bdd_iso_001_quarantine_multi_business_owner_preserves_history`, `test_bdd_iso_001_nobypassrls_all_17_tables_and_with_check_proof`, `test_alembic_round_trip_f6a8d3e21b40`, `test_bdd_iso_001_quarantine_multi_owner_tenant_and_former_staff` — konflik masuk karantina, transaksi lama utuh, RLS menolak akun kedua.

### FG-22 · approval (2 tugas)

- **TASK-APR-001**: `test_bdd_apr_001_and_010_server_reauth_and_idempotency_audit` (autentikasi ulang untuk risiko tinggi, audit), `test_bdd_apr_002_003_011_self_approval_and_persisted_denial_audit` (pengusul tidak dapat menyetujui sendiri), `test_bdd_apr_004_008_009_expired_tampered_canceled_audit` (payload berubah → 409 tanpa efek), dan uji baru `test_bdd_apr_001_version_changed_during_review_has_no_partial_effect` — keputusan terikat pada versi, hash payload, versi kebijakan, dan identitas pemilik.
- **TASK-APR-002**: `test_bdd_apr_005_006_and_007_concurrency_and_revision` — revisi mengembalikan usulan ke `revision_requested` dengan alasan dan versi sumber; usulan kedaluwarsa/batal → 409 tanpa mengubah state.

### FG-34 · automation-policy (2 tugas)

- **TASK-POL-001**: `test_invalid_thresholds_and_nul_bytes_return_422_no_store` — ambang negatif ditolak sebelum penyimpanan; `test_decisions_http.py` membuktikan versi kebijakan baru berlaku untuk usulan berikutnya.
- **TASK-POL-002**: `test_policy_create_draft_activate_and_preserve_provenance`, `test_partial_unique_index_enforces_single_active_revision`, `test_concurrent_activation_leaves_single_active_revision`, `test_idempotency_replay_conflict_and_version_conflict` — aktivasi hanya untuk revisi `draft`/`paused` (versi lama `superseded` ditolak 422 sehingga nomor revisi tidak dipakai ulang), keputusan lama tetap dapat diaudit.

### FG-35 · notifications (2 tugas)

- **TASK-NTF-001**: `test_notification_delivery_and_read_once`, `test_mark_read_filters_pagination_and_version_conflict`, `test_other_account_cross_tenant_and_suspended_with_membership_denied`, `test_concurrent_mark_read_handles_race_safely` — jumlah belum dibaca berkurang tepat satu kali; milik akun lain tidak ada efek parsial.
- **TASK-NTF-002**: `test_preferences_atomic_idempotent_and_concurrent_race`, `test_reject_invalid_notice_settings` — preferensi per kategori tersimpan per pengguna; kategori/kanal tidak dikenal ditolak tanpa mengubah state.

### FG-36 · settings-security (2 tugas)

- **TASK-SEC-001**: `test_bdd_sec_001_owner_and_admin_revoke_optional_processing_consent`, `test_bdd_sec_002_unknown_and_non_ai_purposes_fail_before_any_db_write`, `test_bdd_sec_003_unauthorized_actors_and_cross_tenant_isolation`, `test_bdd_sec_004_idempotent_replay_conflict_and_cross_operation_scoping` — riwayat mencatat pencabutan dan tujuan; tujuan tidak dikenal tidak ada efek parsial.
- **TASK-SEC-002**: `test_bdd_sec_005_ai_consent_revoke_enforcement_gate_and_restore`, `test_bdd_sec_006_unauthorized_and_forged_jwt_role_cannot_revoke_ai_consent`, `test_twenty_worker_concurrent_revoke_race_allows_exactly_one_winner`, `test_adr008_user_allowed_platform_admin_and_quarantined_blocked_with_no_store` — pencabutan menghentikan pemrosesan opsional berikutnya, penegakan terbukti, aktor tidak berwenang ditolak.

## Sisa masalah (residual)

1. `API-IDN-001` dan `API-SES-001` tetap berupa usulan rute; aturan identitas dan sesi diterapkan melalui autentikasi dan provisioning internal (sudah dicatat di `D1-EVIDENCE.md`).
2. Format cookie lama `oxs1` dan non-RLS pada tabel `team_*` (FG-33 yang dipensiunkan) adalah item lanjutan pra-ada di `master`, di luar scope tulis D1.
3. Pada halaman `apps/web/src/features/decisions` (di luar `allowed_write_scope` D1), tombol aksi diaktifkan kembali saat mutasi selesai, sebelum daftar selesai dimuat ulang — ditemukan saat pengujian browser pada D1-EVIDENCE. Halaman `features/approval` sudah menunggu `refetch` sebelum aksi berikutnya; perbaikan yang sama pada halaman decisions memerlukan perluasan scope dan belum dilakukan.
4. Pengujian beban K6, pengiriman surel produksi via Resend, migrasi data pelanggan, serta deployment tidak diuji pada pass ini (disebutkan juga sebagai batas penerimaan di `D1-EVIDENCE.md`).
5. Verifikasi role runtime non-owner pada jalur produksi masih terbuka (catatan `CURRENT-STATE.md`), dan dua peringatan navigasi lama tersisa di `dashboard-page.tsx` serta `bff-client.ts` (pra-ada).

## Perintah verifikasi yang dijalankan

- `docker exec -w /workspace/apps/api oxii-d3-api uv run --locked pytest tests/integration/<berkas D1> -q` untuk 18 berkas integrasi di atas — semua lulus (total 133 uji, termasuk 3 uji baru).
- `docker exec -w /workspace/apps/api oxii-d3-api uv run --locked pytest tests/unit -k "decision or onboarding or approval or automation or notification or settings or auth or session or workspace or business or consent" -q` — 341 lulus.
- `docker exec -w /workspace oxii-d3-api bun run --cwd apps/web vitest run src/features/{onboarding,approval,automation-policy,workspace,decisions}` — 61 lulus; `src/features/{notifications,settings-security,auth}` — 106 lulus.

Blocker: tidak ada. Seluruh pengujian bertarget dapat dijalankan di container `oxii-d3-api` yang sedang aktif; tidak ada ketergantungan eksternal yang menghalangi.
