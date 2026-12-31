# Alokasi SaaS dua peran

PIC bertanggung jawab atas hasil. Owner teknis menjelaskan keahlian. H memerlukan bukti penyedia sebelum integrasi. C mengizinkan pengembangan lokal dengan kontrak terisolasi. Urutan PM mengikuti graf tugas. Bukti lama hanya berlaku pada baseline.

| Urutan PM | PIC | Fitur | Tugas | H | C | Hasil | Branch |
|---|---|---|---|---|---|---|---|
| 1 | PM | FG-06 | TASK-CTX-001 |  | FG-04, FG-37 | Validasi konteks eksekusi agen | `feat/fg06-task-ctx-001-ai-context` |
| 2 | PM | FG-20 | TASK-SIG-001 | FG-17, TASK-CTX-001 | FG-04, FG-37 | meninjau sinyal penurunan omzet | `feat/fg20-task-sig-001-proactive-intelligence` |
| 3 | PM | FG-21 | TASK-ACT-001 | FG-04, TASK-CTX-001 | FG-37 | mengajukan perubahan harga beserta alasan | `feat/fg21-task-act-001-action-center` |
| 4 | PM | FG-26 | TASK-KNO-001 | FG-04, TASK-CTX-001 | FG-37 | menerbitkan revisi panduan retur | `feat/fg26-task-kno-001-knowledge` |
| 5 | PM | FG-20 | TASK-SIG-002 | FG-17, TASK-CTX-001, TASK-SIG-001 | FG-04, FG-37 | mengakui sinyal usaha yang telah ditinjau | `feat/fg20-task-sig-002-acknowledge-a-reviewed-business` |
| 6 | PM | FG-23 | TASK-EXE-001 | FG-22, TASK-ACT-001 | FG-04, FG-37 | menjalankan usulan yang disetujui | `feat/fg23-task-exe-001-execution` |
| 7 | PM | FG-21 | TASK-ACT-002 | FG-04, TASK-CTX-001, TASK-ACT-001 | FG-37 | membatalkan usulan tindakan yang belum disetujui | `feat/fg21-task-act-002-cancel-an-unapproved-action-prop` |
| 8 | PM | FG-06 | TASK-COP-001 | FG-26, TASK-KNO-001 | FG-04, FG-37 | menanyakan kebijakan retur | `feat/fg06-task-cop-001-copilot` |
| 9 | PM | FG-27 | TASK-KGR-001 | FG-26, TASK-KNO-001 | FG-04, FG-37 | menautkan produk ke sumber pengetahuan | `feat/fg27-task-kgr-001-knowledge-graph` |
| 10 | PM | FG-28 | TASK-MEM-001 | FG-26, TASK-KNO-001 | FG-04, FG-37 | mengonfirmasi preferensi dengan bukti | `feat/fg28-task-mem-001-memory` |
| 11 | PM | FG-26 | TASK-KNO-002 | FG-04, TASK-CTX-001, TASK-KNO-001 | FG-37 | mengarsipkan versi pengetahuan yang usang | `feat/fg26-task-kno-002-archive-an-obsolete-knowledge-ve` |
| 12 | PM | FG-30 | TASK-LRN-001 | FG-24, TASK-EXE-001 | FG-04, FG-37 | mencatat hipotesis dari evaluasi | `feat/fg30-task-lrn-001-learning` |
| 13 | PM | FG-23 | TASK-EXE-002 | FG-22, TASK-ACT-001, TASK-EXE-001 | FG-04, FG-37 | mencoba ulang langkah alur kerja yang gagal dengan aman | `feat/fg23-task-exe-002-retry-a-failed-workflow-step-saf` |
| 14 | PM | FG-06 | TASK-COP-002 | FG-26, TASK-KNO-001, TASK-COP-001 | FG-04, FG-37 | menjawab pertanyaan usaha dengan bukti | `feat/fg06-task-cop-002-answer-a-business-question-with` |
| 15 | PM | FG-27 | TASK-KGR-002 | FG-26, TASK-KNO-001, TASK-KGR-001 | FG-04, FG-37 | memastikan entitas produk yang ambigu | `feat/fg27-task-kgr-002-resolve-an-ambiguous-product-ent` |
| 16 | PM | FG-29 | TASK-PER-001 | FG-28, TASK-MEM-001 | FG-04, FG-37 | memilih urutan kartu ringkasan | `feat/fg29-task-per-001-personalization` |
| 17 | PM | FG-28 | TASK-MEM-002 | FG-26, TASK-KNO-001, TASK-MEM-001 | FG-04, FG-37 | mencabut memori preferensi yang telah dikonfirmasi | `feat/fg28-task-mem-002-revoke-a-confirmed-preference-me` |
| 18 | PM | FG-30 | TASK-LRN-002 | FG-24, TASK-EXE-001, TASK-LRN-001 | FG-04, FG-37 | meninjau hipotesis perbaikan sebelum diaktifkan | `feat/fg30-task-lrn-002-review-an-improvement-hypothesis` |
| 19 | PM | FG-06 | TASK-EVL-001 | FG-26, TASK-COP-002 | FG-04, FG-37 | Regresi orkestrasi dan evaluasi AI | `feat/fg06-task-evl-001-ai-evaluation` |
| 20 | PM | FG-29 | TASK-PER-002 | FG-28, TASK-MEM-001, TASK-PER-001 | FG-04, FG-37 | mengembalikan personalisasi ke pengaturan awal | `feat/fg29-task-per-002-reset-personalization-to-default` |
|  | D2 | FG-01 | TASK-PUB-001 |  |  | membuka ringkasan produk | `feat/fg01-task-pub-001-public-discovery` |
|  | D1 | FG-02 | TASK-AUT-001 |  |  | mendaftarkan email dan sandi | `feat/fg02-task-aut-001-authentication` |
|  | D1 | FG-03 | TASK-ONB-001 | FG-04 |  | mengonfirmasi jenis usaha dan target omzet | `feat/fg03-task-onb-001-onboarding` |
|  | D2 | FG-05 | TASK-CMD-001 | FG-17 |  | memilih periode ringkasan penjualan | `feat/fg05-task-cmd-001-command-center` |
|  | D2 | FG-07 | TASK-STR-001 | FG-18 |  | menentukan target margin dan tenggat | `feat/fg07-task-str-001-strategy` |
|  | D2 | FG-08 | TASK-MKT-001 | FG-04 |  | mencatat harga pesaing beserta sumber | `feat/fg08-task-mkt-001-market-intelligence` |
|  | D2 | FG-09 | TASK-CAM-001 | FG-07 |  | menyusun kampanye dengan batas biaya | `feat/fg09-task-cam-001-marketing` |
|  | D2 | FG-10 | TASK-SAL-001 | FG-12, FG-13 | FG-14 | mengonfirmasi dua unit produk dalam pesanan | `feat/fg10-task-sal-001-sales` |
|  | D2 | FG-11 | TASK-INB-001 | FG-12 |  | menautkan percakapan ke pelanggan | `feat/fg11-task-inb-001-inbox` |
|  | D2 | FG-12 | TASK-CUS-001 | FG-04 |  | mencatat nama dan kode pelanggan | `feat/fg12-task-cus-001-customers` |
|  | D2 | FG-13 | TASK-PRD-001 | FG-04 |  | mendaftarkan SKU dan nama produk | `feat/fg13-task-prd-001-catalog` |
|  | D2 | FG-14 | TASK-INV-001 | FG-13 |  | mencadangkan satu unit stok terakhir | `feat/fg14-task-inv-001-inventory` |
|  | D2 | FG-15 | TASK-PUR-001 | FG-13 |  | mencatat pesanan pembelian ke pemasok | `feat/fg15-task-pur-001-procurement` |
|  | D2 | FG-16 | TASK-FIN-001 | FG-04 |  | membukukan pengeluaran Rp25000 | `feat/fg16-task-fin-001-finance` |
|  | D2 | FG-17 | TASK-ANA-001 |  | FG-10, FG-16 | menghitung omzet pesanan terpenuhi per hari | `feat/fg17-task-ana-001-analytics` |
|  | D2 | FG-18 | TASK-TWN-001 | FG-17 |  | membekukan kondisi bisnis per tanggal | `feat/fg18-task-twn-001-digital-twin` |
|  | D2 | FG-19 | TASK-SIM-001 | FG-18 |  | menguji kenaikan harga sepuluh persen | `feat/fg19-task-sim-001-sandbox` |
|  | D1 | FG-22 | TASK-APR-001 | FG-21, FG-34 |  | menyetujui versi usulan yang ditampilkan | `feat/fg22-task-apr-001-approval` |
|  | D2 | FG-24 | TASK-OUT-001 | FG-23 | FG-17 | membandingkan hasil tindakan dengan target | `feat/fg24-task-out-001-outcome` |
|  | D3 | FG-25 | TASK-MED-001 | FG-04 |  | mengunggah foto nota | `feat/fg25-task-med-001-multimodal` |
|  | D3 | FG-31 | TASK-INT-001 | FG-36 |  | mengizinkan koneksi baca katalog | `feat/fg31-task-int-001-integrations` |
|  | D3 | FG-32 | TASK-SYN-001 | FG-13 |  | memeriksa baris impor SKU | `feat/fg32-task-syn-001-import-sync` |
|  | D1 | FG-34 | TASK-POL-001 | FG-04 |  | menetapkan batas persetujuan pengeluaran | `feat/fg34-task-pol-001-automation-policy` |
|  | D1 | FG-35 | TASK-NTF-001 | FG-04 |  | menandai pemberitahuan sebagai dibaca | `feat/fg35-task-ntf-001-notifications` |
|  | D1 | FG-36 | TASK-SEC-001 | FG-04 |  | mencabut izin pemrosesan opsional | `feat/fg36-task-sec-001-settings-security` |
|  | D3 | FG-37 | TASK-BIL-001 | FG-04 |  | memeriksa konsumsi kuota bulanan | `feat/fg37-task-bil-001-billing` |
|  | D3 | FG-38 | TASK-SUP-001 | FG-36 |  | membuka tiket dengan kode insiden | `feat/fg38-task-sup-001-support` |
|  | D3 | FG-39 | TASK-ADM-001 | FG-38 |  | meninjau permintaan akses dukungan terbatas | `feat/fg39-task-adm-001-administration` |
|  | D2 | FG-01 | TASK-PUB-002 |  |  | membuka panduan penggunaan dan informasi privasi | `feat/fg01-task-pub-002-view-public-help-and-privacy` |
|  | D1 | FG-02 | TASK-AUT-002 |  |  | meminta reset kata sandi | `feat/fg02-task-aut-002-request-a-password-reset` |
|  | D1 | FG-03 | TASK-ONB-002 | FG-04 |  | melengkapi profil usaha secara manual | `feat/fg03-task-onb-002-complete-business-profile-manual` |
|  | D2 | FG-05 | TASK-CMD-002 | FG-17 |  | menyimpan periode ringkasan pilihan | `feat/fg05-task-cmd-002-save-a-preferred-summary-period` |
|  | D2 | FG-07 | TASK-STR-002 | FG-18 |  | meninjau kemajuan strategi terhadap KPI | `feat/fg07-task-str-002-review-strategy-progress-against` |
|  | D2 | FG-08 | TASK-MKT-002 | FG-04 |  | membandingkan observasi harga pesaing | `feat/fg08-task-mkt-002-compare-competitor-price-observa` |
|  | D2 | FG-09 | TASK-CAM-002 | FG-07 |  | menyetujui kampanye sebelum penjadwalan | `feat/fg09-task-cam-002-approve-campaign-before-scheduli` |
|  | D2 | FG-10 | TASK-SAL-002 | FG-12, FG-13 | FG-14 | membatalkan pesanan sebelum pemenuhan | `feat/fg10-task-sal-002-cancel-an-order-before-fulfillme` |
|  | D2 | FG-12 | TASK-CUS-002 | FG-04 |  | memperbarui kontak pelanggan dengan persetujuan | `feat/fg12-task-cus-002-update-customer-contact-with-con` |
|  | D2 | FG-13 | TASK-PRD-002 | FG-04 |  | mengarsipkan produk tanpa menghapus riwayat | `feat/fg13-task-prd-002-archive-product-without-deleting` |
|  | D2 | FG-14 | TASK-INV-002 | FG-13 |  | melepas reservasi stok yang tidak lagi diperlukan | `feat/fg14-task-inv-002-release-an-unused-stock-reservat` |
|  | D2 | FG-15 | TASK-PUR-002 | FG-13 |  | mencatat penerimaan barang sebagian | `feat/fg15-task-pur-002-record-partial-goods-receipt` |
|  | D2 | FG-16 | TASK-FIN-002 | FG-04 |  | mencatat pemasukan usaha | `feat/fg16-task-fin-002-record-business-income` |
|  | D2 | FG-17 | TASK-ANA-002 |  | FG-10, FG-16 | membandingkan periode yang setara | `feat/fg17-task-ana-002-compare-equivalent-periods` |
|  | D2 | FG-18 | TASK-TWN-002 | FG-17 |  | membandingkan snapshot usaha deterministik | `feat/fg18-task-twn-002-compare-deterministic-business-s` |
|  | D2 | FG-19 | TASK-SIM-002 | FG-18 |  | membandingkan beberapa skenario harga | `feat/fg19-task-sim-002-compare-multiple-price-scenarios` |
|  | D1 | FG-22 | TASK-APR-002 | FG-21, FG-34 |  | meminta revisi atas usulan yang belum layak | `feat/fg22-task-apr-002-request-revision-of-an-unsuitabl` |
|  | D2 | FG-24 | TASK-OUT-002 | FG-23 | FG-17 | mencatat umpan balik atas hasil terukur | `feat/fg24-task-out-002-record-feedback-on-measured-outc` |
|  | D3 | FG-25 | TASK-MED-002 | FG-04 |  | memperbaiki hasil ekstraksi nota sebelum konfirmasi | `feat/fg25-task-med-002-correct-extracted-receipt-data-b` |
|  | D3 | FG-31 | TASK-INT-002 | FG-36 |  | memutus koneksi penyedia eksternal | `feat/fg31-task-int-002-disconnect-an-external-provider` |
|  | D3 | FG-32 | TASK-SYN-002 | FG-13 |  | mengonfirmasi impor sebagian setelah pratinjau | `feat/fg32-task-syn-002-confirm-partial-import-after-pre` |
|  | D1 | FG-34 | TASK-POL-002 | FG-04 |  | mengaktifkan revisi kebijakan baru | `feat/fg34-task-pol-002-activate-a-new-policy-revision` |
|  | D1 | FG-35 | TASK-NTF-002 | FG-04 |  | mengubah preferensi pemberitahuan per kategori | `feat/fg35-task-ntf-002-change-notification-preferences` |
|  | D1 | FG-36 | TASK-SEC-002 | FG-04 |  | mencabut persetujuan pemrosesan AI opsional | `feat/fg36-task-sec-002-revoke-optional-ai-processing-co` |
|  | D3 | FG-37 | TASK-BIL-002 | FG-04 |  | menangani kuota paket yang telah tercapai | `feat/fg37-task-bil-002-handle-a-reached-plan-quota` |
|  | D3 | FG-38 | TASK-SUP-002 | FG-36 |  | menyunting rahasia dari tiket dukungan | `feat/fg38-task-sup-002-redact-secrets-from-a-support-ti` |
|  | D3 | FG-39 | TASK-ADM-002 | FG-38 |  | mencabut akses dukungan sementara | `feat/fg39-task-adm-002-revoke-temporary-support-access` |
|  | D1 | FG-02 | TASK-AUT-003 |  |  | memverifikasi alamat email | `feat/fg02-task-aut-003-email-verification` |
|  | D1 | FG-02 | TASK-AUT-004 |  |  | mengakhiri sesi akun | `feat/fg02-task-aut-004-session-revocation` |
|  | D1 | FG-02 | TASK-AUT-005 |  |  | menonaktifkan akun secara aman | `feat/fg02-task-aut-005-account-deactivation` |
|  | D2 | FG-10 | TASK-SAL-003 | FG-12, FG-13 | FG-14 | mencatat pembayaran pesanan | `feat/fg10-task-sal-003-order-payment` |
|  | D2 | FG-10 | TASK-SAL-004 | FG-12, FG-13 | FG-14 | mencatat retur dan pengembalian dana | `feat/fg10-task-sal-004-return-refund` |
|  | D2 | FG-10 | TASK-SAL-005 | FG-12, FG-13 | FG-14 | mencatat pemenuhan dan pengiriman pesanan | `feat/fg10-task-sal-005-order-fulfillment` |
|  | D2 | FG-14 | TASK-INV-003 | FG-13 |  | memindahkan stok antar lokasi | `feat/fg14-task-inv-003-stock-transfer` |
|  | D2 | FG-14 | TASK-INV-004 | FG-13 |  | merekonsiliasi jumlah fisik dengan saldo stok | `feat/fg14-task-inv-004-stock-reconciliation` |
|  | D1 | FG-02 | TASK-AUT-006 |  |  | masuk dengan email dan sandi | `feat/fg02-task-aut-006-login` |
|  | D1 | FG-02 | TASK-IDN-001 |  |  | Registrasi USER dan migrasi peran | `feat/fg02-task-idn-001-identity` |
|  | D1 | FG-02 | TASK-SES-001 |  |  | Migrasi sesi dan seed dua akun | `feat/fg02-task-ses-001-sessions` |
|  | D1 | FG-04 | TASK-BIZ-001 | FG-02 |  | Provisioning dan resolusi bisnis tunggal | `feat/fg04-task-biz-001-business` |
|  | D1 | FG-04 | TASK-PRF-001 | FG-02 |  | Bisnis Saya dan navigasi USER | `feat/fg04-task-prf-001-profile` |
|  | D1 | FG-04 | TASK-ISO-001 | FG-02 |  | Migrasi kepemilikan dan RLS | `feat/fg04-task-iso-001-isolation` |
|  | D3 | FG-37 | TASK-PLN-001 | FG-04 |  | Kelola paket dan hak fitur | `feat/fg37-task-pln-001-plans` |
|  | D3 | FG-37 | TASK-SUB-001 | FG-04 |  | Terapkan siklus langganan | `feat/fg37-task-sub-001-subscriptions` |
|  | D3 | FG-37 | TASK-PAY-001 | FG-04 |  | Verifikasi checkout dan faktur | `feat/fg37-task-pay-001-payments` |
|  | D3 | FG-37 | TASK-MTR-001 | FG-04 |  | Reservasi dan pencatatan kuota | `feat/fg37-task-mtr-001-usage` |
|  | D3 | FG-39 | TASK-ACC-001 | FG-38 |  | Navigasi ADMIN dan pengelolaan akun | `feat/fg39-task-acc-001-accounts` |
|  | D3 | FG-39 | TASK-ADJ-001 | FG-38 |  | Koreksi langganan dan audit administratif | `feat/fg39-task-adj-001-adjustments` |
|  | D3 | FG-38 | TASK-TKT-001 | FG-36 |  | Balas tiket USER sebagai ADMIN | `feat/fg38-task-tkt-001-tickets` |

## Arsip

- TASK-INB-002 · D2 · menetapkan prospek kepada staf aktif
- TASK-TEM-001 · D1 · mengundang anggota dengan peran terbatas
- TASK-TEM-002 · D1 · menghapus anggota dan mencabut akses
- TASK-WSP-001 · D3 · memilih ruang kerja berdasarkan slug
- TASK-WSP-002 · D3 · berpindah ruang kerja aktif
