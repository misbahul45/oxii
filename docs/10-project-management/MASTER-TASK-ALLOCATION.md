# Alokasi 87 tugas OXII

PM merangkap AI Engineer dan integrator. D1, D2, dan D3 adalah Developer 1, Developer 2, dan Developer 3. Setiap tugas memiliki satu PIC. Kolom `owner` di registri tetap mencatat peran teknis.

**Gelombang 1–11** adalah urutan alokasi tim. Fase 0 dan fase produk resmi mengikuti [roadmap implementasi](../09-implementation/IMPLEMENTATION-ROADMAP.md). Ambil tugas berikutnya saat prasyaratnya siap. Anggota tim tidak perlu menunggu satu gelombang selesai.

ID lengkap dan nama branch mengikuti [registri tugas](../registry/implementation-tasks.json). Gunakan nama branch persis seperti yang terdaftar, termasuk akhiran yang tampak terpotong. Ringkasan pekerjaan di tabel mengarahkan pembaca ke acceptance criteria tugas.

- **H** mensyaratkan kesiapan fitur penyedia sesuai [registri dependensi](../registry/dependencies.json).
- **C** mensyaratkan kontrak yang disepakati dan bukti integrasi penyedia sebelum penyambungan runtime. Persiapan kontrak, fixture, dan uji dapat berjalan bersamaan.
- **—** berarti tanpa dependensi fitur bisnis. [Definition of Ready](DEFINITION-OF-READY.md) tetap berlaku.

## Tabel tugas

| No. | Gelombang | PIC | Fitur | Task ID | Pekerjaan | Nama branch | Dependensi |
|---:|---:|---|---|---|---|---|---|
| 1 | 1 | D1 | FG-02 | `TASK-AUT-001` | Registrasi email dan password | `feat/fg02-task-aut-001-authentication` | — |
| 2 | 1 | D1 | FG-02 | `TASK-AUT-002` | Reset password | `feat/fg02-task-aut-002-request-a-password-reset` | — |
| 3 | 1 | D1 | FG-02 | `TASK-AUT-003` | Verifikasi email | `feat/fg02-task-aut-003-email-verification` | — |
| 4 | 1 | D1 | FG-02 | `TASK-AUT-004` | Pencabutan sesi | `feat/fg02-task-aut-004-session-revocation` | — |
| 5 | 1 | D1 | FG-02 | `TASK-AUT-005` | Penonaktifan akun | `feat/fg02-task-aut-005-account-deactivation` | — |
| 6 | 1 | D1 | FG-02 | `TASK-AUT-006` | Login email dan password | `feat/fg02-task-aut-006-login` | — |
| 7 | 1 | D2 | FG-01 | `TASK-PUB-001` | Landing publik dan pengenalan produk | `feat/fg01-task-pub-001-public-discovery` | — |
| 8 | 1 | D2 | FG-01 | `TASK-PUB-002` | Panduan dan privasi publik | `feat/fg01-task-pub-002-view-public-help-and-privacy` | — |
| 9 | 2 | D3 | FG-04 | `TASK-WSP-001` | Pilih workspace berdasarkan slug | `feat/fg04-task-wsp-001-workspace` | H FG-02 |
| 10 | 2 | D3 | FG-04 | `TASK-WSP-002` | Ganti workspace aktif | `feat/fg04-task-wsp-002-switch-active-workspace` | H FG-02 |
| 11 | 3 | PM | FG-26 | `TASK-KNO-001` | Publikasi pengetahuan dan sumber RAG | `feat/fg26-task-kno-001-knowledge` | H FG-04 |
| 12 | 3 | PM | FG-26 | `TASK-KNO-002` | Arsipkan versi pengetahuan lama | `feat/fg26-task-kno-002-archive-an-obsolete-knowledge-ve` | H FG-04 |
| 13 | 3 | D1 | FG-33 | `TASK-TEM-001` | Undangan tim dan peran | `feat/fg33-task-tem-001-team` | H FG-04 |
| 14 | 3 | D1 | FG-33 | `TASK-TEM-002` | Hapus anggota dan cabut akses | `feat/fg33-task-tem-002-remove-a-member-and-revoke-acces` | H FG-04 |
| 15 | 3 | D2 | FG-13 | `TASK-PRD-001` | Registrasi produk dan SKU | `feat/fg13-task-prd-001-catalog` | H FG-04 |
| 16 | 3 | D2 | FG-13 | `TASK-PRD-002` | Arsipkan produk dan pertahankan riwayat | `feat/fg13-task-prd-002-archive-product-without-deleting` | H FG-04 |
| 17 | 3 | D3 | FG-12 | `TASK-CUS-001` | Registrasi pelanggan | `feat/fg12-task-cus-001-customers` | H FG-04 |
| 18 | 3 | D3 | FG-12 | `TASK-CUS-002` | Perbarui kontak pelanggan dengan persetujuan | `feat/fg12-task-cus-002-update-customer-contact-with-con` | H FG-04 |
| 19 | 4 | PM | FG-06 | `TASK-COP-001` | Copilot untuk kebijakan retur | `feat/fg06-task-cop-001-copilot` | H FG-26 |
| 20 | 4 | PM | FG-06 | `TASK-COP-002` | Jawaban bisnis berdasarkan bukti | `feat/fg06-task-cop-002-answer-a-business-question-with` | H FG-26 |
| 21 | 4 | D1 | FG-34 | `TASK-POL-001` | Ambang persetujuan otomatisasi | `feat/fg34-task-pol-001-automation-policy` | H FG-33 |
| 22 | 4 | D1 | FG-34 | `TASK-POL-002` | Aktivasi revisi kebijakan | `feat/fg34-task-pol-002-activate-a-new-policy-revision` | H FG-33 |
| 23 | 4 | D2 | FG-14 | `TASK-INV-001` | Reservasi stok | `feat/fg14-task-inv-001-inventory` | H FG-13 |
| 24 | 4 | D2 | FG-14 | `TASK-INV-002` | Lepas reservasi stok | `feat/fg14-task-inv-002-release-an-unused-stock-reservat` | H FG-13 |
| 25 | 4 | D2 | FG-14 | `TASK-INV-003` | Transfer stok antarlokasi | `feat/fg14-task-inv-003-stock-transfer` | H FG-13 |
| 26 | 4 | D2 | FG-14 | `TASK-INV-004` | Rekonsiliasi stok | `feat/fg14-task-inv-004-stock-reconciliation` | H FG-13 |
| 27 | 4 | D3 | FG-16 | `TASK-FIN-001` | Catat pengeluaran | `feat/fg16-task-fin-001-finance` | H FG-04 |
| 28 | 4 | D3 | FG-16 | `TASK-FIN-002` | Catat pemasukan | `feat/fg16-task-fin-002-record-business-income` | H FG-04 |
| 29 | 5 | PM | FG-21 | `TASK-ACT-001` | Usulan tindakan agen | `feat/fg21-task-act-001-action-center` | H FG-04 |
| 30 | 5 | PM | FG-21 | `TASK-ACT-002` | Batalkan usulan yang belum disetujui | `feat/fg21-task-act-002-cancel-an-unapproved-action-prop` | H FG-04 |
| 31 | 5 | D1 | FG-36 | `TASK-SEC-001` | Cabut persetujuan pemrosesan opsional | `feat/fg36-task-sec-001-settings-security` | H FG-04 |
| 32 | 5 | D1 | FG-36 | `TASK-SEC-002` | Cabut persetujuan pemrosesan AI | `feat/fg36-task-sec-002-revoke-optional-ai-processing-co` | H FG-04 |
| 33 | 5 | D2 | FG-11 | `TASK-INB-001` | Tautkan percakapan pelanggan | `feat/fg11-task-inb-001-inbox` | H FG-12 |
| 34 | 5 | D2 | FG-11 | `TASK-INB-002` | Tugaskan lead ke staf | `feat/fg11-task-inb-002-assign-a-lead-to-an-active-staff` | H FG-12 |
| 35 | 5 | D3 | FG-10 | `TASK-SAL-001` | Konfirmasi pesanan | `feat/fg10-task-sal-001-sales` | H FG-12, FG-13 · C FG-14 |
| 36 | 5 | D3 | FG-10 | `TASK-SAL-002` | Pembatalan pesanan | `feat/fg10-task-sal-002-cancel-an-order-before-fulfillme` | H FG-12, FG-13 · C FG-14 |
| 37 | 5 | D3 | FG-10 | `TASK-SAL-003` | Pembayaran pesanan | `feat/fg10-task-sal-003-order-payment` | H FG-12, FG-13 · C FG-14 |
| 38 | 5 | D3 | FG-10 | `TASK-SAL-004` | Retur dan pengembalian dana | `feat/fg10-task-sal-004-return-refund` | H FG-12, FG-13 · C FG-14 |
| 39 | 5 | D3 | FG-10 | `TASK-SAL-005` | Pemenuhan dan pengiriman pesanan | `feat/fg10-task-sal-005-order-fulfillment` | H FG-12, FG-13 · C FG-14 |
| 40 | 6 | PM | FG-28 | `TASK-MEM-001` | Memori agen berdasarkan bukti | `feat/fg28-task-mem-001-memory` | H FG-26 |
| 41 | 6 | PM | FG-28 | `TASK-MEM-002` | Cabut memori preferensi terkonfirmasi | `feat/fg28-task-mem-002-revoke-a-confirmed-preference-me` | H FG-26 |
| 42 | 6 | D1 | FG-22 | `TASK-APR-001` | Persetujuan oleh manusia | `feat/fg22-task-apr-001-approval` | H FG-21, FG-34 |
| 43 | 6 | D1 | FG-22 | `TASK-APR-002` | Minta revisi usulan tindakan | `feat/fg22-task-apr-002-request-revision-of-an-unsuitabl` | H FG-21, FG-34 |
| 44 | 6 | D2 | FG-17 | `TASK-ANA-001` | Analitik omzet harian | `feat/fg17-task-ana-001-analytics` | C FG-10, FG-16 |
| 45 | 6 | D2 | FG-17 | `TASK-ANA-002` | Bandingkan periode setara | `feat/fg17-task-ana-002-compare-equivalent-periods` | C FG-10, FG-16 |
| 46 | 6 | D3 | FG-38 | `TASK-SUP-001` | Tiket dukungan dan kode insiden | `feat/fg38-task-sup-001-support` | H FG-36 |
| 47 | 6 | D3 | FG-38 | `TASK-SUP-002` | Samarkan informasi sensitif | `feat/fg38-task-sup-002-redact-secrets-from-a-support-ti` | H FG-36 |
| 48 | 7 | PM | FG-23 | `TASK-EXE-001` | Eksekusi tindakan agen yang disetujui | `feat/fg23-task-exe-001-execution` | H FG-22 |
| 49 | 7 | PM | FG-23 | `TASK-EXE-002` | Ulangi langkah workflow secara aman | `feat/fg23-task-exe-002-retry-a-failed-workflow-step-saf` | H FG-22 |
| 50 | 7 | D1 | FG-31 | `TASK-INT-001` | Integrasi katalog eksternal | `feat/fg31-task-int-001-integrations` | H FG-36 |
| 51 | 7 | D1 | FG-31 | `TASK-INT-002` | Putuskan koneksi penyedia eksternal | `feat/fg31-task-int-002-disconnect-an-external-provider` | H FG-36 |
| 52 | 7 | D2 | FG-18 | `TASK-TWN-001` | Snapshot Business Digital Twin | `feat/fg18-task-twn-001-digital-twin` | H FG-17 |
| 53 | 7 | D2 | FG-18 | `TASK-TWN-002` | Perbandingan snapshot deterministik | `feat/fg18-task-twn-002-compare-deterministic-business-s` | H FG-17 |
| 54 | 7 | D3 | FG-39 | `TASK-ADM-001` | Tinjau akses dukungan terbatas | `feat/fg39-task-adm-001-administration` | H FG-38 |
| 55 | 7 | D3 | FG-39 | `TASK-ADM-002` | Cabut akses dukungan sementara | `feat/fg39-task-adm-002-revoke-temporary-support-access` | H FG-38 |
| 56 | 8 | PM | FG-20 | `TASK-SIG-001` | Deteksi penurunan omzet | `feat/fg20-task-sig-001-proactive-intelligence` | H FG-17 |
| 57 | 8 | PM | FG-20 | `TASK-SIG-002` | Konfirmasi sinyal bisnis | `feat/fg20-task-sig-002-acknowledge-a-reviewed-business` | H FG-17 |
| 58 | 8 | D1 | FG-24 | `TASK-OUT-001` | Evaluasi hasil tindakan | `feat/fg24-task-out-001-outcome` | H FG-23 · C FG-17 |
| 59 | 8 | D1 | FG-24 | `TASK-OUT-002` | Beri umpan balik atas hasil terukur | `feat/fg24-task-out-002-record-feedback-on-measured-outc` | H FG-23 · C FG-17 |
| 60 | 8 | D2 | FG-07 | `TASK-STR-001` | Target strategi dan tenggat | `feat/fg07-task-str-001-strategy` | H FG-18 |
| 61 | 8 | D2 | FG-07 | `TASK-STR-002` | Progres KPI strategi | `feat/fg07-task-str-002-review-strategy-progress-against` | H FG-18 |
| 62 | 8 | D3 | FG-05 | `TASK-CMD-001` | Periode Business Command Center | `feat/fg05-task-cmd-001-command-center` | H FG-17 |
| 63 | 8 | D3 | FG-05 | `TASK-CMD-002` | Simpan preferensi periode dashboard | `feat/fg05-task-cmd-002-save-a-preferred-summary-period` | H FG-17 |
| 64 | 9 | PM | FG-30 | `TASK-LRN-001` | Hipotesis pembelajaran berkelanjutan | `feat/fg30-task-lrn-001-learning` | H FG-24 |
| 65 | 9 | PM | FG-30 | `TASK-LRN-002` | Tinjau hipotesis perbaikan | `feat/fg30-task-lrn-002-review-an-improvement-hypothesis` | H FG-24 |
| 66 | 9 | D1 | FG-19 | `TASK-SIM-001` | Simulasi harga | `feat/fg19-task-sim-001-sandbox` | H FG-18 |
| 67 | 9 | D1 | FG-19 | `TASK-SIM-002` | Bandingkan skenario | `feat/fg19-task-sim-002-compare-multiple-price-scenarios` | H FG-18 |
| 68 | 9 | D2 | FG-09 | `TASK-CAM-001` | Kampanye pemasaran dan anggaran | `feat/fg09-task-cam-001-marketing` | H FG-07 |
| 69 | 9 | D2 | FG-09 | `TASK-CAM-002` | Persetujuan kampanye | `feat/fg09-task-cam-002-approve-campaign-before-scheduli` | H FG-07 |
| 70 | 9 | D3 | FG-25 | `TASK-MED-001` | Unggah bukti transaksi multimodal | `feat/fg25-task-med-001-multimodal` | H FG-04 |
| 71 | 9 | D3 | FG-25 | `TASK-MED-002` | Koreksi hasil ekstraksi bukti transaksi | `feat/fg25-task-med-002-correct-extracted-receipt-data-b` | H FG-04 |
| 72 | 10 | PM | FG-27 | `TASK-KGR-001` | Tautkan produk di Knowledge Graph | `feat/fg27-task-kgr-001-knowledge-graph` | H FG-26 |
| 73 | 10 | PM | FG-27 | `TASK-KGR-002` | Selesaikan ambiguitas entitas | `feat/fg27-task-kgr-002-resolve-an-ambiguous-product-ent` | H FG-26 |
| 74 | 10 | D1 | FG-32 | `TASK-SYN-001` | Validasi impor SKU | `feat/fg32-task-syn-001-import-sync` | H FG-13 |
| 75 | 10 | D1 | FG-32 | `TASK-SYN-002` | Konfirmasi impor parsial | `feat/fg32-task-syn-002-confirm-partial-import-after-pre` | H FG-13 |
| 76 | 10 | D2 | FG-15 | `TASK-PUR-001` | Pesanan pembelian dari pemasok | `feat/fg15-task-pur-001-procurement` | H FG-13 |
| 77 | 10 | D2 | FG-15 | `TASK-PUR-002` | Penerimaan barang parsial | `feat/fg15-task-pur-002-record-partial-goods-receipt` | H FG-13 |
| 78 | 10 | D3 | FG-08 | `TASK-MKT-001` | Observasi harga kompetitor | `feat/fg08-task-mkt-001-market-intelligence` | H FG-04 |
| 79 | 10 | D3 | FG-08 | `TASK-MKT-002` | Bandingkan harga kompetitor | `feat/fg08-task-mkt-002-compare-competitor-price-observa` | H FG-04 |
| 80 | 11 | PM | FG-29 | `TASK-PER-001` | Personalisasi dashboard adaptif | `feat/fg29-task-per-001-personalization` | H FG-28 |
| 81 | 11 | PM | FG-29 | `TASK-PER-002` | Reset personalisasi | `feat/fg29-task-per-002-reset-personalization-to-default` | H FG-28 |
| 82 | 11 | D1 | FG-35 | `TASK-NTF-001` | Status baca notifikasi | `feat/fg35-task-ntf-001-notifications` | H FG-04 |
| 83 | 11 | D1 | FG-35 | `TASK-NTF-002` | Preferensi notifikasi | `feat/fg35-task-ntf-002-change-notification-preferences` | H FG-04 |
| 84 | 11 | D2 | FG-37 | `TASK-BIL-001` | Kuota penggunaan langganan | `feat/fg37-task-bil-001-billing` | H FG-04 |
| 85 | 11 | D2 | FG-37 | `TASK-BIL-002` | Penanganan batas kuota | `feat/fg37-task-bil-002-handle-a-reached-plan-quota` | H FG-04 |
| 86 | 11 | D3 | FG-03 | `TASK-ONB-001` | Onboarding bisnis lewat percakapan | `feat/fg03-task-onb-001-onboarding` | H FG-04 |
| 87 | 11 | D3 | FG-03 | `TASK-ONB-002` | Lengkapi profil bisnis secara manual | `feat/fg03-task-onb-002-complete-business-profile-manual` | H FG-04 |

## Beban kerja

| Gelombang | PM | D1 | D2 | D3 | Total | Kumulatif |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0 | 6 | 2 | 0 | 8 | 8/87 |
| 2 | 0 | 0 | 0 | 2 | 2 | 10/87 |
| 3 | 2 | 2 | 2 | 2 | 8 | 18/87 |
| 4 | 2 | 2 | 4 | 2 | 10 | 28/87 |
| 5 | 2 | 2 | 2 | 5 | 11 | 39/87 |
| 6 | 2 | 2 | 2 | 2 | 8 | 47/87 |
| 7 | 2 | 2 | 2 | 2 | 8 | 55/87 |
| 8 | 2 | 2 | 2 | 2 | 8 | 63/87 |
| 9 | 2 | 2 | 2 | 2 | 8 | 71/87 |
| 10 | 2 | 2 | 2 | 2 | 8 | 79/87 |
| 11 | 2 | 2 | 2 | 2 | 8 | 87/87 |
| **Total** | **18** | **24** | **22** | **23** | **87** | **87/87** |

| PIC | Tugas | Bagian dari 87 tugas | Story point |
|---|---:|---:|---:|
| PM | 18 | 20,7% | 72 |
| D1 | 24 | 27,6% | 92 |
| D2 | 22 | 25,3% | 86 |
| D3 | 23 | 26,4% | 89 |
| **Total** | **87** | **100%** | **339** |

Story point berasal dari [registri cerita](../registry/user-stories.json). Seluruh penyedia H dan C berada di gelombang lebih awal dari konsumennya. Kesiapan tetap dinilai per tugas berdasarkan bukti penyedia.

## Instruksi per PIC

| PIC | Prioritas awal | Serah terima |
|---|---|---|
| PM | Tinjau bukti Fase 0 dan pekerjaan AI yang sudah ada. Setelah FG-04 siap, tinjau KNO-001 dan KNO-002. Siapkan PER-001 dan PER-002 sesudah FG-28 diterima. | Koordinasikan kontrak sumber, approval, eksekusi, metrik, dan outcome. Tunjuk reviewer independen untuk pekerjaan sendiri. Catat keputusan penerimaan per tugas. |
| D1 | Tinjau enam tugas AUT dari kode di `master`. Lengkapi bukti masing-masing. Mulai Team setelah FG-04 siap. | Serahkan bukti identitas dan sesi ke D3. Serahkan kontrak role, policy, dan approval ke PM. Tinjau kembali potongan lokal POL-001, APR-001, dan OUT-001. |
| D2 | Tinjau landing PUB-001 di `master`. Siapkan PUB-002 untuk bantuan dan privasi publik. Lanjutkan Catalog setelah FG-04 siap. | Serahkan identitas produk dan kontrak reservasi ke D3. Gunakan ledger penjualan dan keuangan dari D3 untuk melanjutkan ANA-001 dan ANA-002. Serahkan bukti metrik ke PM dan D1. |
| D3 | Tinjau WSP-001 dan WSP-002 dari kode di `master`. Cocokkan bukti lifecycle dengan FG-02 dan koordinasikan migrasi lokal melalui PM. | Serahkan bukti workspace dan sesi tenant ke seluruh tim. Serahkan kontrak ledger penjualan dan keuangan ke D2 setelah keduanya siap. |

Lihat [papan proyek](PROJECT-BOARD.md) untuk membedakan kode di baseline, bukti lokal, dan status resmi.

## Aturan pengerjaan

1. Cocokkan tugas dengan PIC, [Definition of Ready](DEFINITION-OF-READY.md), kontrak, dan bukti yang sudah ada.
2. Untuk tugas siap yang masih memerlukan perubahan, gunakan satu branch sesuai registri dari baseline `master` terbaru. Gunakan satu PR ke `master` untuk setiap tugas.
3. Tinjau kode yang sudah tersedia. Lengkapi selisih terhadap acceptance criteria pada branch tugas. Catat bukti per tugas jika satu commit lama mencakup beberapa tugas.
4. Hubungkan konsumen setelah bukti H dan C yang dibutuhkan tersedia. Catat tugas penyedia, PIC, dan bukti yang dibutuhkan apabila tertahan.
5. Ikuti [alur PR](PR-WORKFLOW.md). Pemilik repositori menangani commit dan push. PM mengoordinasikan penerimaan serta merge sesuai aturan repositori.

| Area | Penanggung jawab |
|---|---|
| Frontend, backend, dan kontrak modul | PIC tugas |
| Router global dan klien API hasil generator | PM |
| Urutan dan head Alembic | PM bersama Database Engineer |
| Navigasi global dan Docker Compose | PM |
| Registri, keputusan acceptance, dan merge ke `master` | PM |

Sampaikan kebutuhan perubahan berkas bersama ke PM beserta task ID, jalur berkas, kontrak, dan bukti uji. PM menjadwalkan perubahan pada berkas yang sama secara berurutan.

## Checklist per tugas

Gunakan satu salinan checklist pada setiap PR. Isi alasan untuk bagian yang tidak berlaku. [Definition of Done](DEFINITION-OF-DONE.md) tetap menjadi syarat penerimaan.

- [ ] Frontend memenuhi acceptance criteria.
- [ ] Backend memenuhi acceptance criteria.
- [ ] Skema dan migrasi database teruji bila diperlukan.
- [ ] Kontrak API dan validasi sesuai spesifikasi.
- [ ] Otorisasi dan isolasi tenant teruji.
- [ ] Unit test lulus.
- [ ] Integration test lulus.
- [ ] E2E sesuai alur yang digunakan lulus.
- [ ] Dokumentasi dan bukti siap ditinjau.
- [ ] Pemilik repositori mendorong branch dan PR tersedia.
- [ ] PM menerima hasil review dan menggabungkan PR ke `master`.

[Daftar bagian](README.md)
