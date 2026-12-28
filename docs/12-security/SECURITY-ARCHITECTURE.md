# Arsitektur keamanan

## Aset dan batas kepercayaan

| Aset | Dampak utama | Batas yang harus mengontrol akses |
|---|---|---|
| data transaksi, tenant, customer, finance | kebocoran atau perubahan ledger/stok | browser → BFF/API → repository/database |
| sesi, API key, provider credentials | takeover atau penyalahgunaan provider | browser/server config → API/provider adapter |
| proposal, approval, policy | aksi bisnis tanpa izin | agent/workflow → policy service → human approver → executor |
| upload dokumen dan hasil retrieval | parser abuse atau prompt injection | upload → parser → knowledge store → model |
| job, webhook, event, checkpoint | replay, duplicate effect, state poisoning | QStash/provider → signed receiver → job service |
| log, trace, support tooling | bocor data sensitif atau privilege escalation | aplikasi → observability/support access |

## Ancaman dan kontrol desain

| Abuse path | Aset | Kontrol |
|---|---|---|
| pengguna mengubah `tenant_id` pada request | data tenant | actor context dari sesi; filter repository; composite constraint; test silang tenant |
| approval lama dipakai untuk payload baru | ledger, stok, harga | approval terikat version/hash/expiry; executor memvalidasi ulang |
| dokumen memerintahkan model memanggil tool tulis | aksi bisnis | pisahkan content dan instruction; allow-list; tool service mengotorisasi ulang |
| callback diulang atau signature palsu | job dan outbox | verifikasi signature; timestamp/replay protection; idempotency key; ownership lease |
| upload mislabeled atau terlalu besar | parser dan availability | validasi isi, size cap, parser sandbox/time budget, karantina |
| timeout provider menghasilkan retry duplikat | external effect | tandai `unknown`; rekonsiliasi sebelum retry |
| support melihat tenant tanpa izin | customer data | access request beralasan, owner approval, scope/expiry, audit |
| secret masuk client/log | credentials | server-only config, redaction, secret scanning, rotasi melalui prosedur |

Dokumen ini adalah threat-informed design, bukan audit runtime. Status implementasi harus dikonfirmasi dari kode dan test pada task masing-masing.

[Daftar bagian](README.md)
