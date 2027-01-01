# D3 · Laporan penerimaan FG-37/38/39

Cakupan pass ini: 13 tugas aktif D3 pada `docs/registry/implementation-tasks.json` — FG-37 (billing: TASK-BIL-001, TASK-BIL-002, TASK-PLN-001, TASK-SUB-001, TASK-PAY-001, TASK-MTR-001), FG-38 (support: TASK-SUP-001, TASK-SUP-002, TASK-TKT-001), FG-39 (administration: TASK-ADM-001, TASK-ADM-002, TASK-ACC-001, TASK-ADJ-001). Yang disentuh hanya modul `apps/api/oxii/modules/{billing,support,administration}`, tes pembandingnya, dan dokumen ini. Integrasi/impor/resit, berkas bersama, registri, E2E ditangani parent.

## Perubahan pada pass ini

1. `apps/api/oxii/modules/billing/payments.py` — `apply_webhook` kini memperlakukan event bertanda tangan apa pun yang tiba untuk faktur berstatus `PAID` sebagai `duplicate`: tidak ada `PaymentRecord` baru, tidak ada transition langganan. Sebelumnya event "sukses" duplikat dengan `event_id`/`payment_id` baru menambah pembayaran kedua, dan event `payment.failed` yang terlambat menurunkan langganan `ACTIVE` menjadi `PAST_DUE`.
2. `apps/api/oxii/modules/administration/service.py` — koreksi `period_end` kini memvalidasi ISO 8601, wajib memuat zona waktu, dan harus lebih besar dari `period_start` (422/409 bersih, tanpa efek parsial). Sebelumnya nilai tanpa zona waktu diterima (200) dan nilai terbalik jatuh ke `IntegrityError` → 500 lewat check constraint `subscription_period_ordered`.
3. Tiga tes integrasi baru (gagal sebelum perbaikan, lulus sesudahnya):
   - `tests/integration/test_billing_payments.py::test_paid_invoice_ignores_late_and_duplicate_signed_events`
   - `tests/integration/test_support_flow.py::test_admin_reply_after_grant_revocation_is_denied_not_replayed`
   - `tests/integration/test_administration_flow.py::test_adjustment_validates_period_end_without_partial_change`

## Bukti per tugas

### FG-37 · Billing

| Tugas | Kriteria | Bukti (tes lulus) | Catatan |
|---|---|---|---|
| TASK-BIL-001 | sisa kuota memakai hak paket periode aktif | `test_billing_quota_requests_and_limits`, `test_billing_quota_is_tenant_scoped` (integrasi `test_billing_payments.py`) | `rights_subscription` memakai `QUOTA_RIGHTS_STATUSES` + periode aktif; tumpang tindih ditolak lewat `_reject_overlap` |
| TASK-BIL-002 | aksi di atas kuota ditolak dengan pemakaian dan pilihan paket | `test_billing_quota_requests_and_limits` (QUOTA_EXHAUSTED + `used`/`remaining` + daftar `plans`), `test_billing_quota_is_tenant_scoped` (tanpa langganan → `NO_ACTIVE_SUBSCRIPTION`, state utuh) | meter/hak tidak tersedia → penolakan sebelum commit |
| TASK-PLN-001 | versi harga lama tetap bisa diaudit, paket tidak mengubah peran | `test_plans_authorization_and_replay`, `test_two_writers_one_schedule`, `test_retry_after_activation_and_immutable_audit`, `test_revocation_while_waiting_for_a_plan_prevents_write` (integrasi `test_billing_plans.py`) | riwayat versi via `history`; peran ADMIN/USER tidak disentuh modul paket |
| TASK-SUB-001 | periode aktif tidak bertumpuk, perubahan paket berlaku pada waktu efektif | `test_checkout_closes_the_trial_and_opens_a_paid_period`, `test_plan_change_takes_effect_at_the_next_period`, `test_service_transitions_follow_the_state_machine` (integrasi `test_billing_subscriptions.py`) | `period_start` terjadwal = `period_end` periode berjalan; cek tumpang tindih via `overlapping_active_subscriptions` |
| TASK-PAY-001 | callback sah ganda/terlambat tidak menggandakan pembayaran | `test_checkout_webhook_activation_and_idempotency` (checkout idempoten, tanda tangan, duplikat event, tampered → 422), `test_late_callback_records_payment_once_and_does_not_reactivate`, `test_failed_payment_webhook_is_recorded_once`, **baru** `test_paid_invoice_ignores_late_and_duplicate_signed_events`, `test_payments_are_tenant_scoped` | perbaikan pass ini: faktur `PAID` menolak event apa pun selanjutnya sebagai `duplicate` |
| TASK-MTR-001 | permintaan serentak tidak melampaui batas, retry dihitung sekali | `test_parallel_service_reserves_grant_exactly_one`, `test_parallel_http_retries_count_once`, `test_quota_exhaustion_and_monthly_reset_window`, `test_usage_isolation_and_cross_business_finish` (integrasi `test_billing_usage.py`) | `uq_usage_business_operation` + lock pada baris langganan |

### FG-38 · Support

| Tugas | Kriteria | Bukti (tes lulus) | Catatan |
|---|---|---|---|
| TASK-SUP-001 | tiket punya nomor pelacakan tanpa akses otomatis ke data | `test_open_ticket_positive_and_replay`, `test_open_ticket_rejects_secret_attachment_without_partial_effect`, `test_open_ticket_requires_auth`, `test_user_list_and_detail_isolation` (integrasi `test_support_flow.py`) | `TKT-` dari hash id; lampiran berisi rahasia → 422 tanpa efek parsial; `incident_code` duplikat → 409 |
| TASK-SUP-002 | tiket menyimpan ringkasan tersunting tanpa kredensial/token | `test_redaction_flow_and_br_sup_002` | bila rahasia masih ada di isi/ringkasan → 422 dan versi tidak berubah; replay idempoten |
| TASK-TKT-001 | hanya pembuka tiket membaca balasan; lampiran disaring | `test_admin_ticket_reply_requires_grant_and_filters_secrets`, **baru** `test_admin_reply_after_grant_revocation_is_denied_not_replayed` | admin tanpa grant → 403; balasan berisi rahasia → 422; setelah pencabutan, replay balasan ditolak 403 (pemeriksaan grant sebelum replay idempotensi), sesi operator yang dicabut → 401 |

### FG-39 · Administration

| Tugas | Kriteria | Bukti (tes lulus) | Catatan |
|---|---|---|---|
| TASK-ADM-001 | jejak audit memuat alasan dan masa berlaku; tanpa persetujuan pemilik ditolak | `test_review_requires_admin_and_owner_approval` (tanpa `owner_approval` → 409, tetap `requested`, tanpa `administrative_actions`), `test_review_positive_audit_reason_and_expiry_and_replay` | audit + `administrative_actions` memuat reason dan `expires_at`; replay idempoten |
| TASK-ADM-002 | pencabutan mengakhiri akses, setiap penggunaan bisa diaudit | `test_revoke_blocked_by_active_operator_session_then_succeeds` | grant tidak cocok → 409; sesi operator masih aktif → 409; sukses mencatat action + audit, replay sekali |
| TASK-ACC-001 | suspensi mencabut sesi, pemulihan tercatat, tanpa akses isi bisnis | `test_account_suspend_revokes_sessions_and_restore_logs`, `test_admin_account_cannot_be_suspended` | setelah suspend, `/api/v1/auth/me` → 401; action menyimpan before/after; akun ADMIN dilindungi 403 |
| TASK-ADJ-001 | perubahan menyimpan alasan, nilai sebelum/sesudah, pelaku | `test_adjustment_stores_reason_before_after_actor`, **baru** `test_adjustment_validates_period_end_without_partial_change` | `expected_before` salah → 409; status tidak valid → 422; perbaikan pass ini: `period_end` tanpa zona waktu / ≤ `period_start` ditolak 422/409 tanpa efek parsial |

Isolasi peran dijaga di lapis identitas: `enforce_platform_boundary` (`tests/unit/test_d3_access.py`) menolak USER pada rute platform dan ADMIN pada rute bisnis, dan `_session_role` hanya memberikan peran ADMIN pada tenant platform terisolasi — jadi pemeriksaan `role == "ADMIN"` di modul support/administration sudah cukup aman.

## Verifikasi yang dijalankan (pass ini)

- `docker exec -w /workspace/apps/api oxii-d3-api uv run --locked pytest` untuk 6 berkas integrasi billing/support/administration + 7 berkas unit D3: **191 lulus** (termasuk 3 tes baru).
- `docker exec -w /workspace/apps/api oxii-d3-api uv run --locked pytest tests/integration/test_platform_separation.py`: 2 lulus.
- `docker exec -w /workspace oxii-d3-api bun run --cwd apps/web vitest run src/features/billing src/features/support`: **19 lulus** (3 berkas).
- `ruff check` dan `ruff format --check` pada modul dan tes yang disentuh: lulus. `mypy --strict` pada `oxii/modules/billing/payments.py` dan `oxii/modules/administration/service.py`: tanpa error.
- Tidak ada git write, deployment, kredensial, gateway nyata, berkas bersama, registri, atau delegasi.

## Celah nyata yang tersisa

1. **Webhook yang ditolak (mismatch amount/currency/period_start) tidak menyimpan catatan penolakan**: klaim event ikut rollback saat 422, sehingga event tampered yang di-replay akan diproses ulang (selalu 422). Ini konsisten dengan perilaku idempoten, tetapi tidak ada jejak `REJECTED` yang persisten.
2. **Payload webhook tidak memuat `period_end`**, sehingga kecocokan faktur hanya memeriksa amount, currency, dan `period_start`.
3. **Toleransi tanda tangan webhook tetap 300 detik** dan tidak ada rotasi kunci untuk `PAYMENTS_WEBHOOK_SECRET`; pengujian hanya memakai provider sandbox — tidak ada gateway pembayaran nyata.
4. **Penolakan periode tumpang tindih bersifat aplikasi** (`lock_business` + `_reject_overlap` saat baca), bukan constraint eksklusi di database.
5. Koreksi ADMIN kini menaikkan versi langganan di bawah kunci baris. Pengulangan dengan kunci yang sama mempertahankan versi.
6. **`incident_code` unik secara global** antar-tenant, bukan per bisnis.
7. **Redaksi tiket memindai isi pesan dan kolom tiket**, nama lampiran pesan hanya dipindai saat penulisan (sudah dicegah di awal).
8. Halaman administrasi memakai komponen `Desk` di `apps/web/src/features/support/desk.tsx` untuk akun, tiket, koreksi dan akses sementara.
9. Angka k6/E2E pada D3-EVIDENCE adalah fixture lokal, bukan kapasitas produksi; E2E ditangani parent.
