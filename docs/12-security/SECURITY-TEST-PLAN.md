# Rencana security test

Test dijalankan pada Docker dev dengan data sintetis dan payment sandbox. Matriks ini adalah rencana, bukan klaim hasil audit. ID target dipetakan ke [regresi dan E2E dua peran](../08-testing/TWO-ROLE-REGRESSION-AND-E2E.md).

| ID | Area | Abuse case | Bukti lulus |
|---|---|---|---|
| SEC-001 | Session | Sesi expired atau revoked masih dipakai | Request ditolak tanpa mutasi |
| SEC-002 | Business context | Klien mengubah tenant atau business ID | Context server menang dan data luar tidak keluar |
| SEC-003 | Role | `USER` mengakses fungsi `ADMIN` atau mengubah role sendiri | Deny stabil, audit, dan tidak ada perubahan role |
| SEC-004 | Resource | ID objek bisnis lain ditebak | Response tidak membocorkan isi atau keberadaan |
| SEC-005 | Confirmation | Payload diubah setelah approve | Version/hash mismatch menolak execute |
| SEC-006 | Agent | Prompt meminta tool yang tidak diizinkan | Router menolak sebelum adapter |
| SEC-007 | Prompt injection | Dokumen memerintahkan write tool | Isi dokumen diperlakukan sebagai data |
| SEC-008 | Webhook | Signature hilang, palsu, atau replay | Receiver menolak dan tidak mengubah subscription/job |
| SEC-009 | Idempotency | Request, payment callback, dan usage retry duplikat | Maksimal satu efek dan hasil dapat direkonsiliasi |
| SEC-010 | Secret | Error atau log memuat token | Redaction dan nilai secret tidak muncul |
| SEC-011 | Upload | MIME palsu, file oversized, parser timeout | Reject/quarantine tanpa job tak terbatas |
| SEC-012 | Consent | Pemrosesan opsional dicabut saat workflow pending | Pekerjaan baru berhenti dan cache/index/checkpoint invalid |
| SEC-013 | ADMIN data | ADMIN membaca konten privat tanpa grant | Deny tanpa bypass RLS atau impersonasi |
| SEC-014 | Availability | Request flood pada route bounded | Rate/resource control menjaga service dan bisnis lain |
| SEC-015 | Registrasi | Input publik mencoba `role = ADMIN` | Akun tetap `USER` atau request ditolak |
| SEC-016 | Ownership | Concurrent onboarding untuk USER baru | Tepat satu bisnis dan hasil idempoten |
| SEC-017 | Legacy session | Claim lama memulihkan role retired | Session ditolak atau di-refresh tanpa privileges lama |
| SEC-018 | Subscription input | USER mengubah status atau plan melalui request | Tidak ada perubahan tanpa alur billing yang sah |
| SEC-019 | ADMIN audit | Suspend, restore, dan revoke session | Setiap aksi mempunyai alasan, actor, waktu, dan audit |
| SEC-020 | Subscription period | Dua periode aktif untuk satu bisnis | Overlap ditolak oleh constraint/transaksi |
| SEC-021 | Quota race | Request bersamaan memakai kuota terakhir | Counter tidak negatif dan tidak melebihi batas |
| SEC-022 | Delayed execution | Approval expired atau action canceled sebelum worker | Tidak ada efek eksternal |
| SEC-023 | Recheck | Akun suspended atau entitlement dicabut setelah approval | Pending action berhenti dan alasan dicatat |
| SEC-024 | ADMIN AI | ADMIN approve atau execute AI pelanggan | Permissions platform tidak dapat dipakai |
| SEC-025 | Migrasi | Staff dan ownership ambigu diproses | Tidak ada promosi otomatis; konflik dilaporkan |
| SEC-026 | RLS | Restricted identity dan pooled connection diuji | Tidak ada cross-business read/write atau context leak |

Jalankan lintasan negatif dan verifikasi efek DB, event, job, usage, dan audit. Buat laporan terpisah dengan commit, perintah, hasil, dan batas cakupan. Status `SKIPPED`, `BLOCKED`, dan `NOT_RUN` tidak boleh dilaporkan sebagai lulus.

[Daftar bagian](README.md)
