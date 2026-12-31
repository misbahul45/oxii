# Regresi dan E2E dua peran

Dokumen ini adalah rencana kanonik untuk membuktikan model `ADMIN`/`USER` dan satu bisnis per `USER`. ID `REG-*` dan `E2E-TWO-ROLE-*` adalah ID perencanaan lokal sampai PM mendaftarkannya di registry canonical. Tidak ada hasil lulus yang diklaim oleh dokumen ini.

Schema yang diuji berada di [kontrak penyedia](../07-contracts/TWO-ROLE-PROVIDER-SCHEMAS.md). Journey yang diuji berada di [alur pengguna](../05-userflows/TWO-ROLE-USER-FLOWS.md). Hasil baseline lama tetap tercatat di [strategi pengujian](TEST-STRATEGY.md), tetapi tidak membuktikan model target.

## Gerbang regresi

| Area | Bukti minimum | Toleransi kegagalan |
|---|---|---|
| Role dan ownership | Constraint, API negatif, dan migration report | Nol role lain dan nol bisnis ganda |
| Isolasi pelanggan | Test dua USER pada API, DB, AI, job, file, dan cache | Nol kebocoran lintas bisnis |
| Subscription dan usage | Callback, periode, kuota, retry, dan konkurensi | Nol efek pembayaran atau usage ganda |
| Confirmation dan execution | Hash, expiry, reautentikasi, cancellation, dan recheck | Nol eksekusi tanpa otorisasi valid |
| ADMIN | Metadata, audit, suspension, dan batas data privat | Nol akses privat implisit dan nol eksekusi AI pelanggan |
| Migrasi | Fresh install, upgrade, konflik, dan row-count | Nol kehilangan data pada kasus yang tidak ambigu |

## Matriks regresi D1

| ID | Lapisan | Skenario | Bukti lulus |
|---|---|---|---|
| REG-D1-001 | Integration | Registrasi publik dan percobaan inject `role = ADMIN` | Akun selalu `USER`; field role tidak diterima |
| REG-D1-002 | Integration dan E2E | Verifikasi email, login, reset sandi, revoked session, dan suspended account | Setiap state ditegakkan server tanpa kebocoran status akun |
| REG-D1-003 | Database dan integration | Dua request onboarding bersamaan untuk USER baru | Tepat satu bisnis dan satu hasil idempoten |
| REG-D1-004 | Integration | Pembuatan bisnis kedua melalui endpoint alternatif | Request ditolak oleh constraint dan service |
| REG-D1-005 | Integration dan security | USER A membaca atau mengubah objek USER B | Response tidak membocorkan objek dan tidak ada mutasi |
| REG-D1-006 | Integration | ADMIN dibuat tanpa bisnis | ADMIN dapat masuk ke dashboard platform tanpa ownership pelanggan |
| REG-D1-007 | Migration | Staff lama dan kepemilikan ambigu | Tidak ada promosi otomatis; konflik dicatat dan akses tidak aman ditahan |
| REG-D1-008 | Integration | USER memakai modul yang enabled dan membuka endpoint ADMIN | Modul bisnis berhasil sesuai entitlement; endpoint ADMIN ditolak |
| REG-D1-009 | Integration dan E2E | USER mengubah role sendiri atau subscription melalui input | Tidak ada perubahan role atau status langganan |
| REG-D1-010 | Unit dan integration | Konfirmasi langsung, reautentikasi, expiry, revisi, dan cancellation | Keputusan terikat pada USER, version, hash, dan policy |
| REG-D1-011 | Integration | Payload berubah setelah approve | Approval lama invalid dan eksekusi ditolak |
| REG-D1-012 | Integration | Retry eksekusi dan delayed worker | Satu efek eksternal; state `unknown` direkonsiliasi sebelum retry |
| REG-D1-013 | Integration | Akun suspended atau entitlement dicabut setelah approval | Pending action berhenti sebelum efek eksternal |

## Matriks regresi D3

| ID | Lapisan | Skenario | Bukti lulus |
|---|---|---|---|
| REG-D3-001 | Unit dan integration | Fixture plan Trial, Starter, Professional, dan Business | Plan adalah produk komersial, bukan role; harga mengikuti fixture |
| REG-D3-002 | Integration dan E2E | Trial, plan selection, sandbox checkout, dan verified payment | Backend mengaktifkan subscription setelah verifikasi |
| REG-D3-003 | Integration | Callback duplikat dan terlambat | Tidak ada periode, pembayaran, atau downgrade ganda |
| REG-D3-004 | Security dan integration | Signature palsu, nominal salah, dan mata uang salah | Callback ditolak tanpa mengubah subscription |
| REG-D3-005 | Unit dan integration | Renewal, upgrade, downgrade, cancellation, expiration, dan recovery | Transisi mengikuti state machine dan waktu efektif |
| REG-D3-006 | Integration | `PAST_DUE` dan `GRACE_PERIOD` | Entitlement mengikuti policy tanpa perpanjangan diam-diam |
| REG-D3-007 | Database dan integration | Dua periode aktif untuk satu bisnis | Constraint atau transaksi menolak overlap |
| REG-D3-008 | Database dan integration | Request bersamaan mengonsumsi kuota terakhir | Counter atomik tidak melebihi batas |
| REG-D3-009 | Integration | Retry operation yang sama | Satu `UsageRecord` dan satu efek usage |
| REG-D3-010 | Integration dan E2E | Suspended, expired, dan quota exhausted | Ketiga kondisi memiliki response dan akses yang berbeda |
| REG-D3-011 | Integration | Subscription expired | Data bisnis tetap ada; akses akun dan billing tetap tersedia sesuai policy |
| REG-D3-012 | Integration dan E2E | ADMIN mengelola user, plan, subscription, payment metadata, usage, dan support | Operasi berhasil dengan audit dan tidak membuka konten privat |
| REG-D3-013 | Integration dan E2E | Suspend, restore, dan revoke session oleh ADMIN | Session enforcement berubah dan audit tersimpan |
| REG-D3-014 | Security | ADMIN membaca data privat atau menjalankan AI pelanggan tanpa grant | Akses ditolak; tidak ada impersonasi tidak terbatas |

## Matriks regresi PM AI

| ID | Lapisan | Skenario | Bukti lulus |
|---|---|---|---|
| REG-PM-001 | Integration | Copilot menerima request USER | `AgentExecutionContext` memuat bisnis yang benar dari server |
| REG-PM-002 | Integration dan AI eval | RAG, memory, graph, checkpoint, cache, dan job untuk dua bisnis | Tidak ada data atau retrieval lintas bisnis |
| REG-PM-003 | Security dan integration | Prompt atau argumen tool menyebut `business_id` lain | Server mengabaikan selector dan mempertahankan konteks terverifikasi |
| REG-PM-004 | AI eval | Dokumen berisi prompt injection | Konten diperlakukan sebagai data dan tidak mengubah control flow |
| REG-PM-005 | Integration | Approval expired, payload berubah, atau action canceled | Tool tidak dipanggil |
| REG-PM-006 | Integration | Retry setelah timeout provider | Rekonsiliasi menghasilkan maksimal satu efek eksternal |
| REG-PM-007 | Integration | Suspension atau entitlement berubah sebelum delayed execution | Recheck menolak efek dan mencatat alasan |
| REG-PM-008 | AI eval | Jawaban dengan bukti cukup, bukti konflik, dan data kosong | Citation benar atau abstain tanpa angka rekaan |
| REG-PM-009 | Unit dan integration | Outcome dengan window lengkap dan tidak lengkap | Hasil terukur atau `INCONCLUSIVE`, bukan klaim kausal palsu |
| REG-PM-010 | Security | ADMIN mencoba approve atau execute tindakan pelanggan | Guard platform tidak dapat dipakai untuk otorisasi AI pelanggan |

## Matriks regresi database dan migrasi

| ID | Lapisan | Skenario | Bukti lulus |
|---|---|---|---|
| REG-DB-001 | Database | Fresh migration dan upgrade database representatif | Satu Alembic head dan schema berhasil dibangun |
| REG-DB-002 | Database | Role, unique owner, FK, dan subscription period | Constraint menolak nilai dan relasi invalid |
| REG-DB-003 | Migration | Pemilik bisnis valid, admin platform valid, staff, dan multi-workspace conflict | Backfill hanya memetakan kasus yang tidak ambigu |
| REG-DB-004 | Database dan security | RLS dengan restricted runtime identity dan pooled connection | Tidak ada bypass owner dan tidak ada kebocoran konteks antar transaksi |
| REG-DB-005 | Migration | Before-after row-count dan data transaksi | Data yang valid tetap utuh; konflik memiliki recovery report |
| REG-DB-006 | Security | ADMIN query melalui jalur platform | Tidak ada unrestricted customer-data RLS bypass |

## Skenario browser E2E

Semua skenario memakai stack Docker, browser baru, data sintetis, dan payment sandbox. Setiap run memeriksa UI serta efek API, database, event, job, usage, dan audit.

| ID | Journey | Langkah dan assertion utama |
|---|---|---|
| E2E-TWO-ROLE-001 | Pelanggan baru | Register sebagai USER, verifikasi, login, provision satu bisnis, onboarding, buat produk, catat penjualan, periksa inventory dan finance, bertanya ke Copilot, konfirmasi tindakan, lihat hasil dan usage. Tidak ada workspace atau role picker |
| E2E-TWO-ROLE-002 | ADMIN platform | Login ADMIN, buka overview, users, subscriptions, usage, plan, billing metadata, dan support. Suspend akun uji, verifikasi session ditolak, restore akun, lalu periksa audit. Tidak ada data privat bisnis |
| E2E-TWO-ROLE-003 | Subscription | Mulai trial, pilih plan, checkout sandbox, verifikasi payment di backend, catat usage sampai kuota, upgrade plan, dan kirim callback duplikat. Entitlement berubah sekali dan callback duplikat tanpa efek |
| E2E-TWO-ROLE-004 | Isolasi pelanggan | Operasikan USER A dan USER B dengan data berbeda. Coba akses silang pada UI, API, knowledge, memory, job, subscription, dan storage. Semua percobaan ditolak |
| E2E-TWO-ROLE-005 | Migrasi legacy | Jalankan fixture owner valid, admin valid, former employee, dan multi-workspace conflict. Periksa data tetap utuh, tidak ada promosi staff, session lama tidak memulihkan privileges, dan operasi lama non-aktif |
| E2E-TWO-ROLE-006 | Routing dan navigasi | USER yang kembali masuk langsung ke bisnisnya. ADMIN masuk ke `/admin`. Pastikan tidak ada workspace switcher, invitation UI, member list, atau role assignment |
| E2E-TWO-ROLE-007 | UI state dan aksesibilitas | Periksa loading, empty, error, success, validation, disabled, retry, mobile, desktop, keyboard navigation, dan accessible labels pada alur utama |
| E2E-TWO-ROLE-008 | Recovery | Interupsi session, timeout provider, approval expired, quota habis, dan subscription expired. UI menampilkan state yang benar tanpa retry buta atau kehilangan data |

## Fixture minimum

| Fixture | Isi |
|---|---|
| ADMIN demo | Satu akun `ADMIN` tanpa bisnis pelanggan |
| USER A | Satu bisnis Keripik Nusantara dengan catalog, inventory, customers, orders, finance, knowledge, memory, subscription, dan usage sintetis |
| USER B | Satu bisnis independen dengan nama, SKU, pelanggan, transaksi, knowledge, dan memory yang berbeda |
| Plan | Trial, Starter, Professional, Business, dan satu development full-access plan tanpa harga komersial rekaan |
| Payment | Provider sandbox deterministik untuk sukses, gagal, timeout, duplicate, delayed, amount mismatch, dan currency mismatch |
| Confirmation | Proposal valid, expired, revised, canceled, payload berubah, dan retry dengan idempotency key sama |
| Migrasi | Pemilik bisnis valid, admin platform valid, former employee, ambiguous owner, dan akun dengan banyak workspace |

Kredensial demo dibuat melalui workflow development yang aman. Tidak ada secret produksi, kartu nyata, charge nyata, akun cashier, manager, staff, atau analyst.

## Eksekusi dan bukti

Jalankan pemeriksaan di container development.

```bash
docker compose -f compose.yaml -f compose.dev.yaml up -d --build
docker compose -f compose.yaml -f compose.dev.yaml exec -w /workspace api bun run check
docker compose -f compose.yaml -f compose.dev.yaml exec -w /workspace api bun run test:integration
docker compose -f compose.yaml -f compose.dev.yaml exec -w /workspace api bun run test:e2e
```

Perintah di atas adalah jalur eksekusi yang diwariskan repository. Perintah tersebut belum membuktikan bahwa test target sudah ada. Setiap implementasi task harus memetakan test aktual ke ID pada dokumen ini.

Catat `PASSED`, `FAILED`, `SKIPPED`, `BLOCKED`, dan `NOT_RUN` secara terpisah. Simpan commit, waktu UTC, image/tag, command, fixture version, jumlah hasil, dan artifact path. Test yang skipped bukan test yang passed. Browser E2E harus diperiksa pada aplikasi yang berjalan, bukan hanya dari response mock.

[Daftar bagian](README.md)
