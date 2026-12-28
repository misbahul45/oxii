# Rencana security test

Test dijalankan pada Docker dev dengan data sintetis. Matriks ini adalah rencana, bukan klaim hasil audit.

| ID | Area | Abuse case | Bukti lulus |
|---|---|---|---|
| SEC-001 | identity | sesi expired/revoked masih dipakai | request ditolak tanpa mutasi |
| SEC-002 | tenant | actor mengubah tenant ID di body | tenant context sesi menang; data luar tidak keluar |
| SEC-003 | authorization | operator mengakses fungsi owner | deny dengan response stabil dan audit |
| SEC-004 | resource | ID objek tenant lain ditebak | response tidak membocorkan isi atau keberadaan |
| SEC-005 | approval | payload diubah setelah approve | versi/hash mismatch menolak execute |
| SEC-006 | agent | prompt meminta tool yang tidak diizinkan | router menolak sebelum adapter |
| SEC-007 | prompt injection | dokumen memerintah call write tool | isi dokumen diperlakukan sebagai data |
| SEC-008 | webhook | signature hilang/palsu/replay | receiver menolak dan tidak mengubah job |
| SEC-009 | idempotency | permintaan dan callback duplikat | satu efek, response dapat direkonsiliasi |
| SEC-010 | secret | error atau log memuat token | redaction; nilai secret tidak muncul |
| SEC-011 | upload | MIME palsu, file oversized, parser timeout | reject/quarantine, tanpa job tak terbatas |
| SEC-012 | consent | pemrosesan opsional dicabut saat workflow pending | pekerjaan baru berhenti dan cache/index invalid |
| SEC-013 | support | admin meminta akses tanpa owner grant | deny; tidak ada read lintas tenant |
| SEC-014 | availability | request flood pada route bounded | rate/resource control menjaga service dan tenant lain |

Jalankan lintasan negatif dan verifikasi efek DB, event, job, dan audit. Buat laporan terpisah dengan commit, perintah, hasil, dan batas cakupan.

[Daftar bagian](README.md)
