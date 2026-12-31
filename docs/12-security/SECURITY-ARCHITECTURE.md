# Arsitektur keamanan

## Aset dan batas kepercayaan

| Aset | Dampak utama | Batas yang harus mengontrol akses |
|---|---|---|
| Data transaksi, bisnis, pelanggan, dan finance | Kebocoran atau perubahan ledger/stok | Browser ke BFF/API ke repository/database dengan konteks bisnis |
| Metadata akun, subscription, usage, dan audit platform | Privilege escalation atau manipulasi platform | Browser ADMIN ke API ADMIN ke platform service |
| Sesi, API key, payment webhook, dan provider credentials | Takeover atau penyalahgunaan provider | Browser/server config → API/provider adapter |
| Proposal, confirmation, dan policy | Aksi bisnis tanpa otorisasi | Agent/workflow ke policy service ke USER confirmation ke executor |
| Upload dokumen dan hasil retrieval | Parser abuse atau prompt injection | Upload ke parser ke knowledge store ke model |
| Job, webhook, event, dan checkpoint | Replay, duplicate effect, state poisoning | QStash/provider ke signed receiver ke job service |
| Log, trace, support tooling, dan derived AI data | Bocor data sensitif atau akses lintas bisnis | Aplikasi ke observability/support boundary |

## Ancaman dan kontrol desain

| Abuse path | Aset | Kontrol |
|---|---|---|
| Signup publik mencoba membuat `ADMIN` atau mengubah role sendiri | Identity dan platform | Registrasi selalu `USER`; role hanya diubah melalui proses platform yang terkontrol |
| Klien mengubah `tenant_id`, `workspace_id`, atau `business_id` | Data bisnis | Context dari sesi dan ownership server; filter repository; composite constraint |
| `USER` membuka endpoint `ADMIN` | Metadata platform | Guard `role = ADMIN` di server dan test negatif |
| ADMIN membaca konten privat pelanggan | Data bisnis dan derived AI | Metadata boundary, tidak ada bypass RLS, grant dukungan yang eksplisit dan terbatas |
| Onboarding konkurensi membuat bisnis ganda | Ownership | Unique `owner_user_id`, transaksi, dan idempotency |
| Approval lama dipakai untuk payload baru | Ledger, stok, dan harga | Confirmation terikat pada USER, version/hash/expiry; executor memvalidasi ulang |
| Callback payment duplikat, palsu, atau salah nominal | Subscription dan invoice | Signature, timestamp, delivery dedupe, amount/currency validation, transaksi |
| Request konkurensi melebihi kuota | Usage dan biaya | Counter atomik dan unique operation reference |
| Dokumen memerintahkan model memanggil tool tulis | Aksi bisnis | Pisahkan content dan instruction; allowlist; tool service mengotorisasi ulang |
| Akun suspended atau entitlement dicabut sebelum delayed execution | Efek eksternal | Recheck segera sebelum side effect dan hentikan pending action |
| Upload mislabeled atau terlalu besar | Parser dan availability | Validasi isi, size cap, parser sandbox/time budget, karantina |
| Timeout provider menghasilkan retry duplikat | External effect | Tandai `unknown`; rekonsiliasi sebelum retry |
| Support melakukan impersonasi tidak terbatas | Data privat | Grant beralasan, scope/expiry, revocation, audit, tanpa impersonasi umum |
| Secret masuk client atau log | Credentials | Server-only config, redaction, secret scanning, rotasi |

Dokumen ini adalah threat-informed design, bukan audit runtime. Status implementasi harus dikonfirmasi dari kode dan test pada task masing-masing. Matriks bukti target berada di [security test plan](SECURITY-TEST-PLAN.md) dan [regresi dua peran](../08-testing/TWO-ROLE-REGRESSION-AND-E2E.md).

[Daftar bagian](README.md)
