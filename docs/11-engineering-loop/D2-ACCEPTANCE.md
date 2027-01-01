# D2 Acceptance — penutupan 36 tugas aktif D2

Tanggal peninjauan: pass fokus ini. Ruang lingkup tulis hanya modul `commerce`, `growth`, `insights`, penemuan publik/landing, fitur web terkait, dan berkas uji yang bersangkutan. Tidak ada perubahan pada registri, berkas bersama, tidak ada penulisan git, deployment, kredensial, maupun delegasi.

## Cara verifikasi

- Audit acceptance setiap tugas di `docs/registry/implementation-tasks.json` (36 tugas `IN_REVIEW` ber-PIC D2; `TASK-INB-002` tetap `RETIRED`) terhadap implementasi aktual di `apps/api/oxii/modules/{commerce,growth,insights}` dan `apps/web/src/features/{operations,public-discovery,landing}`.
- Prioritas audit: kebenaran stok dan keuangan, atomicity (tidak ada efek parsial saat penolakan), isolasi tenant, dan reachability alur nyata dari BFF `/bff/operations` ke rute `/api/v1/*`.
- Uji targeted dijalankan dalam container via `docker exec -w /workspace/apps/api oxii-d3-api uv run --locked pytest ...` dan `docker exec -w /workspace oxii-d3-api bun run --cwd apps/web vitest run ...`.

## Hasil verifikasi

| Pemeriksaan | Hasil |
|---|---|
| `test_commerce.py`, `test_growth.py`, `test_insights.py`, `test_commerce_http.py`, `test_insights_http.py`, `test_draft_sales.py`, `test_finance_setup.py`, `test_price_execution.py`, `test_product_evidence.py`, `test_operations.py`, `test_d2_acceptance.py` (baru), `tests/unit/test_business_operation_routes.py` | 51 lulus |
| Vitest web: `src/features/operations`, `src/features/public-discovery`, `src/features/landing` | 58 lulus (6 berkas) |
| Kontrak form web vs OpenAPI (`contracts.node.test.ts`) | lulus; daftar operasi = 35 tugas D2 non-FG-01 aktif dan setiap form cocok dengan skema HTTP |
| E2E Playwright (`landing.spec.ts`, `business-operations.spec.ts`, `public-help.spec.ts`) | tidak dijalankan pada pass ini (di luar dua perintah targeted); hasil sebelumnya tercatat di `D2-EVIDENCE.md` (17 lulus) |

## Perbaikan pada pass ini

Audit adversarial menulis 9 uji regresi baru di `apps/api/tests/integration/test_d2_acceptance.py` (satu-satunya berkas baru selain dokumen ini). Seluruh probe lulus tanpa mengubah kode produksi: tidak ditemukan cacat pada cabang yang diuji. Uji baru mengisi celah cabang negatif berikut:

- atomicity konfirmasi pesanan multi-barang (barang kedua kekurangan stok tidak leaving order/cadangan parsial) dan duplikasi produk dalam satu pesanan;
- pembatalan pesanan yang sudah dibayar atau sudah dipenuhi ditolak tanpa efek samping (saldo cadangan tetap);
- pembayaran melebihi saldo dan referensi ganda tidak menambah baris `payments`;
- retur pada pesanan belum terpenuhi ditolak, retur kumulatif melebihi jumlah terpenuhi ditolak, refund melebihi pembayaran tertangkap ditolak;
- pemenuhan tanpa pelunasan penuh dan pemenuhan ulang ditolak, stok turun tepat satu kali, cadangan `consumed` tidak bisa dilepas;
- transfer ke lokasi yang sama / tidak dikenal / stok lokasi asal kurang ditolak tanpa menulis `stock_moves`; rekonsiliasi tanpa persetujuan, saldo berubah sejak dibaca, dan hitung fisik di bawah cadangan ditolak;
- penerimaan barang melebihi pesanan tidak mengubah stok;
- metrik harian tanpa zona waktu usaha ditolak; beku potret tanpa snapshot metrik ditolak; evaluasi dengan jendela ukur masih terbuka ditolak; umpan balik pada hasil yang belum diverifikasi ditolak;
- kontak duplikat ditolak, nomor ambigu mengembalikan error "multiple", penyebutan eksplisit tetap mengikat pelanggan yang dipilih; persetujuan kampanye dengan versi basi ditolak.

## Bukti per tugas

| Tugas | Kriteria inti | Implementasi | Bukti uji (lulus) | Status |
|---|---|---|---|---|
| TASK-PUB-001 | ringkasan produk + tautan daftar tanpa sesi, tanpa efek parsial | `apps/web/src/app/(public)/page.tsx`, `features/landing` (`getLandingAction` mengembalikan null saat pendaftaran tidak tersedia) | `landing-links` test, `landing.spec.ts` (e2e, lihat D2-EVIDENCE) | TERIMA |
| TASK-PUB-002 | panduan + privasi tampil tanpa sesi | `GET /api/v1/help` tanpa sesi (`public_help_router.py`), `(public)/help/page.tsx` | `test_business_operation_routes.py::test_help_returns_only_public_links_without_a_session`, `help-error.test.tsx` | TERIMA |
| TASK-CMD-001 | kartu omzet memuat periode dan sumber; periode terbalik ditolak | `SelectSummaryPeriod` (`insights/command_center.py`) | `test_insights.py` (kartu + "reversed"), `test_insights_http.py` | TERIMA |
| TASK-CMD-002 | periode tersimpan lengkap dari snapshot; sumber tidak lengkap ditolak | `SaveSummaryPeriod` | `test_insights.py` ("saved", "reversed", "incomplete") | TERIMA |
| TASK-STR-001 | rencana mencatat selisih margin; tenggat lewat ditolak | `PlanStrategy` (`growth/strategy.py`) | `test_growth.py` ("Deadline", `margin_delta`) | TERIMA |
| TASK-STR-002 | kemajuan dari baseline/target/periode; versi basi ditolak | `ReviewStrategyProgress` | `test_growth.py` (`progress` 0.5), `test_growth.py` HTTP 409 | TERIMA |
| TASK-MKT-001 | observasi menampilkan tanggal dan sumber; tanpa sumber ditolak | `RecordMarketObservation` | `test_growth.py` ("source") | TERIMA |
| TASK-MKT-002 | perbandingan menampilkan produk, harga, sumber, waktu; observasi tak terverifikasi ditolak | `CompareMarketObservations` | `test_growth.py` (`price_spread`) | TERIMA |
| TASK-CAM-001 | draf memuat sasaran tanpa kirim; biaya melebihi batas ditolak | `DraftCampaign` (`sent=False`) | `test_growth.py` ("budget", `sent is False`) | TERIMA |
| TASK-CAM-002 | hanya setelah tinjauan + cek anggaran; versi basi/draf nonaktif ditolak | `ApproveCampaign` | `test_growth.py` ("review"), `test_d2_acceptance.py` (versi basi, non-draft) | TERIMA |
| TASK-SAL-001 | harga saat konfirmasi tersimpan, dua unit dicadangkan; kuantitas melebihi stok tidak mengubah state | `ConfirmOrder` (`commerce/sales.py`) | `test_commerce.py` (snapshot harga, cadangan 2, over-qty tanpa order, replay idempoten), `test_d2_acceptance.py` (multi-barang atomik, duplikat produk) | TERIMA |
| TASK-SAL-002 | batal sebelum pemenuhan melepas cadangan satu kali; fulfilled/cancelled aman | `CancelOrder` | `test_commerce.py` (lepas sekali, replay, batal ulang ditolak), `test_d2_acceptance.py` (pesanan bayar/terpenuhi ditolak tanpa efek) | TERIMA, lihat sisa gap G1 |
| TASK-SAL-003 | pembayaran terhubung ke pesanan benar; jumlah/uang tidak cocok aman | `RecordPayment` (mata uang hanya IDR, cek saldo) | `test_commerce.py` (partial/overpay), `test_d2_acceptance.py` (overpay + referensi ganda tanpa baris baru) | TERIMA |
| TASK-SAL-004 | retur hanya atas pesanan terpenuhi; refund ≤ pembayaran tertangkap | `RecordReturn` | `test_commerce.py` (cap refund), `test_d2_acceptance.py` (non-fulfilled, retur kumulatif, refund berlebih) | TERIMA |
| TASK-SAL-005 | pemenuhan butuh pelunasan, bukti terhubung, stok turun sekali | `FulfillOrder` | `test_commerce.py` (butuh bayar, konsumsi stok), `test_d2_acceptance.py` (tanpa bayar, ulang, cadangan consumed) | TERIMA |
| TASK-INB-001 | percakapan tertaut ke satu pelanggan; nomor cocok dua pelanggan aman | `LinkConversation` | `test_growth.py` ("No customer"), `test_d2_acceptance.py` (auto-link by nomor, "multiple", eksplisit) | TERIMA |
| TASK-CUS-001 | kode pelanggan unik dan dapat dicari | `RegisterCustomer` + `growth_data` | `test_growth.py` ("already in use", replay, daftar pelanggan) | TERIMA |
| TASK-CUS-002 | kontak baru tersimpan dengan persetujuan, perubahan sensitif diaudit | `UpdateCustomerContact` (consent wajib, versi optimistik, uniq phone/email, `previous` tersimpan; audit via AuditLog di `perform`) | `test_growth.py` (tanpa consent → 403), `test_d2_acceptance.py` (duplikat ditolak) | TERIMA |
| TASK-PRD-001 | produk muncul tepat sekali per SKU; SKU bekas ditolak | `RegisterProduct` (unique constraint `(tenant_id, sku)`) | `test_commerce.py` (duplikat SKU) | TERIMA |
| TASK-PRD-002 | arsip tanpa menghapus riwayat; pesanan terbuka/cadangan aktif menghalangi | `ArchiveProduct` + flag `archived` di snapshot; `ConfirmOrder`/draf menolak produk arsip | `test_commerce.py` (open order memblokir, konfirmasi arsip ditolak) | TERIMA |
| TASK-INV-001 | cadangan unit terakhir → tersedia 0, fisik tetap 1; sudah dicadangkan aman | `ReserveStock` (kunci baris, `expected_available`) | `test_commerce.py` (tersedia 0, double-reserve ditolak, expected mismatch) | TERIMA |
| TASK-INV-002 | pelepasan menambah tersedia satu kali; riwayat tetap; sudah dilepas/terpenuhi aman | `ReleaseReservation` | `test_commerce.py` (lepas sekali, replay, double-release ditolak), `test_d2_acceptance.py` (consumed ditolak) | TERIMA |
| TASK-INV-003 | mutasi keluar/masuk seimbang satu transaksi; lokasi tak dikenal/stok kurang aman | `TransferStock` (dua `StockMove` ±q, saldo global dijaga) | `test_commerce.py` (seimbang), `test_d2_acceptance.py` (lokasi sama/tak dikenal/stok lokasi kurang tanpa `stock_moves`) | TERIMA |
| TASK-INV-004 | selisih jadi adjustment terlacak tanpa menghapus riwayat; tanpa persetujuan/saldo berubah aman | `ReconcileStock` | `test_commerce.py` (adjustment), `test_d2_acceptance.py` (tanpa approval, expected basi, fisik < cadangan) | TERIMA |
| TASK-PUR-001 | total = kuantitas × harga tanpa menambah stok; kuantitas nol aman | `CreatePurchaseOrder` | `test_commerce.py` (total, tanpa stok) | TERIMA |
| TASK-PUR-002 | penerimaan sebagian tercatat terpisah; diterima melebihi pesanan aman | `RecordReceipt` (akumulasi per produk, cap) | `test_commerce.py` ("exceeds"), `test_d2_acceptance.py` (stok tidak berubah saat over-receipt, status received) | TERIMA |
| TASK-FIN-001 | saldo turun tepat Rp25000; referensi ganda aman | `PostExpense` (unique `(tenant_id, reference)` + cek) | `test_insights.py` (saldo -25000, "already posted", replay, konflik idempotensi) | TERIMA |
| TASK-FIN-002 | pemasukan mencatat akun/nilai/uang/tanggal/kategori; nilai non-positif/uang tak didukung aman | `RecordIncome` (hanya IDR, amount > 0) | `test_insights.py` ("Currency", ledger) | TERIMA |
| TASK-ANA-001 | omzet pesanan terpenuhi per hari, batal dikecualikan; tanpa zona waktu aman | `ComputeMetric` + `revenue_by_day` (hanya `fulfilled`) | `test_insights.py` (pesanan batal dikecualikan), `test_d2_acceptance.py` (tanpa settings ditolak) | TERIMA |
| TASK-ANA-002 | periode setara dibandingkan dengan sumber dan perubahan; periode tak setara aman | `ComparePeriods` | `test_insights.py` ("not comparable", `change`) | TERIMA |
| TASK-TWN-001 | potret mencatat versi metrik dan waktu potong; metrik beda periode ditolak | `FreezeBusinessSnapshot` | `test_insights.py` (frozen, source_version, cut_off), `test_d2_acceptance.py` (tanpa metrik ditolak) | TERIMA |
| TASK-TWN-002 | selisih memakai versi sumber dan cut-off; snapshot tenant lain ditolak | `CompareSnapshots` (lookup tenant-scoped) | `test_insights.py` (delta), `test_d2_acceptance.py` (cross-tenant → 403) | TERIMA |
| TASK-SIM-001 | selisih margin tampil tanpa mengubah harga aktif; biaya dasar tak diketahui aman | `SimulatePriceChange` | `test_insights.py` (harga aktif tidak berubah) | TERIMA |
| TASK-SIM-002 | skenario dibandingkan tanpa ubah data operasional; baseline basi ditolak | `CompareScenarios` | `test_insights.py` (2 skenario) | TERIMA |
| TASK-OUT-001 | evaluasi mencatat selisih dan jendela; jendela terbuka aman | `Evaluate` (`learning/evaluate.py`) | `test_insights.py` (delta, window), `test_d2_acceptance.py` (jendela terbuka ditolak) | TERIMA |
| TASK-OUT-002 | umpan balik terhubung ke hasil terverifikasi; jendela terbuka/hasil belum diverifikasi aman | `RecordOutcomeFeedback` | `test_insights.py` (recorded), `test_d2_acceptance.py` (outcome tak ada → 403, jendela terbuka ditolak) | TERIMA |

TASK-INB-002 tetap `RETIRED` sesuai registri dan tidak dikerjakan.

## Mekanisme bersama yang diverifikasi

- **Idempotensi**: `perform` menyimpan `receipt` per (user, Idempotency-Key); replay mengembalikan hasil asli, payload berbeda dengan key sama menolak dengan `IdempotencyConflictError` (diuji untuk pesanan, pelanggan, pengeluaran).
- **Atomicity**: setiap perintah berjalan dalam satu transaksi (`factory.begin()`); penolakan `ValueError` → 409 tanpa efek parsial (diverifikasi dengan assertion baris tabel pada uji baru).
- **Isolasi tenant**: semua query memfilter `tenant_id`; `perform` mengunci baris tenant dan menyetel `app.tenant_id`; objek tenant lain → 403 (diuji untuk akun keuangan, snapshot potret, dan objek commerce pada `test_commerce.py::test_cross_tenant_objects_are_forbidden`).
- **Otorisasi**: perintah bisnis mensyaratkan kepemilikan terverifikasi (`verified_owner`); peran non-owner ditolak (`test_commerce.py::test_non_owner_role_is_forbidden`, `test_insights.py`).
- **Reachability**: BFF `/bff/operations` memetakan ID operasi ke rute tetap, memvalidasi masukan, dan meneruskan `Idempotency-Key`; `contracts.node.test.ts` membuktikan tiap operasi D2 aktif punya form dan path `/api/v1/*` yang cocok dengan OpenAPI.

## Sisa gap dan catatan

- **G1 — pembatalan pesanan yang sudah dibayar ditolak.** `CancelOrder` menolak pesanan apa pun yang memiliki pembayaran ("Paid orders cannot be cancelled") sebelum memeriksa status. Ini lebih ketat dari narasi state machine "belum fulfilled", tetapi dipilih sadar demi kebenaran finansial: membatalkan pesanan yang sudah tertangkap pembayarannya tanpa alur refund akan merusak neraca. State tetap utuh saat penolakan (atomik, diverifikasi). Jika produk menghendaki pembatalan berbayar, perlu fitur refund-on-cancel tersendiri.
- **G2 — alokasi stok per lokasi.** Cadangan (`reserved`) tidak dikurangi per lokasi saat transfer; transfer memeriksa ketersediaan global lalu saldo lokasi asal. Kebijakan primary-first pada `branch_quantities`/`sync_locations` perlu peninjauan pemilik produk (sudah dicatat di `D2-EVIDENCE.md`).
- **G3 — e2e Playwright, k6, kesamaan piksel, dan deployment tidak dijalankan pada pass ini** (hanya targeted test via dua perintah docker yang diizinkan). Hasil sebelumnya tercatat di `D2-EVIDENCE.md`.
- **G4 — pesan error pembatalan.** Untuk pesanan terpenuhi yang sudah dibayar, pesan error yang muncul adalah "Paid orders cannot be cancelled" (pemeriksaan pembayaran lebih dulu), bukan "status fulfilled"; state tetap aman. Perbaikan kosmetik, tidak mengubah perilaku.
- **G5 — `LinkConversation` dengan nomor yang cocok banyak pelanggan** hanya terjangkau bila ada duplikat kontak yang ditulis di luar perintah (perintah menolak duplikat); cabang "multiple" tetap diuji dan ditolak dengan benar.

## Artefak

- Uji regresi baru: `apps/api/tests/integration/test_d2_acceptance.py` (9 uji, lulus).
- Tidak ada perubahan kode produksi, registri, atau berkas bersama pada pass ini; tidak ada penulisan git.
