# Registri alur pengguna

Tabel di bawah adalah baseline historis untuk 87 alur usulan. [Registry machine-readable](../registry/user-flows.json) tetap menjadi sumber canonical dan tidak diubah oleh dokumen ini. Gunakan [alur pengguna dua peran](TWO-ROLE-USER-FLOWS.md) sebagai acuan produk aktif.

Dokumen target mensuperses actor dan goal lama yang bertentangan. `UF-WSP-001`, `UF-WSP-002`, `UF-TEM-001`, `UF-TEM-002`, dan `UF-INB-002` berstatus retired pada target. ID lama dipertahankan untuk traceability. Seluruh entri tetap merupakan rencana atau riwayat, bukan bukti perilaku runtime.

| id | feature | actor | route | goal | result |
|---|---|---|---|---|---|
| UF-PUB-001 | FG-01 | pengunjung | / | membuka ringkasan produk | tautan pendaftaran tampil tanpa sesi |
| UF-AUT-001 | FG-02 | pemilik | /authentication | mendaftarkan email dan sandi | akun menunggu verifikasi email |
| UF-ONB-001 | FG-03 | pemilik | /onboarding | mengonfirmasi jenis usaha dan target omzet | profil menyimpan jawaban yang dikonfirmasi |
| UF-WSP-001 | FG-04 | pemilik | /workspace | memilih ruang kerja berdasarkan slug | hanya data ruang kerja terpilih yang tampil |
| UF-CMD-001 | FG-05 | pemilik | /command-center | memilih periode ringkasan penjualan | kartu omzet menyertakan periode dan sumber |
| UF-COP-001 | FG-06 | pemilik | /copilot | menanyakan kebijakan retur | jawaban mencantumkan kutipan dokumen aktif |
| UF-STR-001 | FG-07 | pemilik | /strategy | menentukan target margin dan tenggat | rencana mencatat selisih dari margin awal |
| UF-MKT-001 | FG-08 | analis | /market-intelligence | mencatat harga pesaing beserta sumber | observasi menampilkan tanggal dan asal harga |
| UF-CAM-001 | FG-09 | pemasar | /marketing | menyusun kampanye dengan batas biaya | draf memuat sasaran tanpa mengirim pesan |
| UF-SAL-001 | FG-10 | kasir | /sales | mengonfirmasi dua unit produk dalam pesanan | pesanan menyimpan harga saat konfirmasi dan reservasi dua unit |
| UF-INB-001 | FG-11 | staf penjualan | /inbox | menautkan percakapan ke pelanggan | riwayat tampil pada satu pelanggan yang dipilih |
| UF-CUS-001 | FG-12 | staf penjualan | /customers | mencatat nama dan kode pelanggan | kode dapat dicari dalam ruang kerja |
| UF-PRD-001 | FG-13 | pengelola katalog | /catalog | mendaftarkan SKU dan nama produk | produk muncul tepat sekali saat dicari lewat SKU |
| UF-INV-001 | FG-14 | petugas gudang | /inventory | mencadangkan satu unit stok terakhir | stok tersedia nol dan stok fisik tetap satu |
| UF-PUR-001 | FG-15 | pembeli | /procurement | mencatat pesanan pembelian ke pemasok | total mengikuti kuantitas dikali harga tanpa menambah stok |
| UF-FIN-001 | FG-16 | bendahara | /finance | membukukan pengeluaran Rp25000 | saldo akun berkurang tepat Rp25000 |
| UF-ANA-001 | FG-17 | analis | /analytics | menghitung omzet pesanan terpenuhi per hari | hasil mengecualikan pesanan batal |
| UF-TWN-001 | FG-18 | analis | /digital-twin | membekukan kondisi bisnis per tanggal | snapshot mencatat versi metrik dan waktu potong |
| UF-SIM-001 | FG-19 | pemilik | /sandbox | menguji kenaikan harga sepuluh persen | selisih margin tampil tanpa mengubah harga aktif |
| UF-SIG-001 | FG-20 | pemilik | /proactive-intelligence | meninjau sinyal penurunan omzet | peringatan menunjukkan nilai awal dan selisih |
| UF-ACT-001 | FG-21 | manajer | /action-center | mengajukan perubahan harga beserta alasan | usulan berversi menunggu keputusan tanpa efek eksternal |
| UF-APR-001 | FG-22 | penyetuju | /approval | menyetujui versi usulan yang ditampilkan | keputusan terikat pada versi dan identitas penyetuju |
| UF-EXE-001 | FG-23 | operator | /execution | menjalankan usulan yang disetujui | satu pekerjaan memiliki bukti hasil untuk versi tersebut |
| UF-OUT-001 | FG-24 | analis | /outcome | membandingkan hasil tindakan dengan target | evaluasi mencatat selisih dan jendela pengukuran |
| UF-MED-001 | FG-25 | operator | /multimodal | mengunggah foto nota | pratinjau menunggu konfirmasi tanpa pembukuan |
| UF-KNO-001 | FG-26 | editor | /knowledge | menerbitkan revisi panduan retur | pencarian mengutip versi yang diterbitkan |
| UF-KGR-001 | FG-27 | editor | /knowledge-graph | menautkan produk ke sumber pengetahuan | relasi menyertakan bukti yang dapat dibuka |
| UF-MEM-001 | FG-28 | pemilik | /memory | mengonfirmasi preferensi dengan bukti | memori dapat ditinjau dan dicabut |
| UF-PER-001 | FG-29 | anggota | /personalization | memilih urutan kartu ringkasan | urutan tersimpan hanya untuk akun sendiri |
| UF-LRN-001 | FG-30 | analis | /learning | mencatat hipotesis dari evaluasi | hipotesis menautkan bukti tanpa mengubah kebijakan aktif |
| UF-INT-001 | FG-31 | pemilik | /integrations | mengizinkan koneksi baca katalog | koneksi mencatat cakupan dan waktu persetujuan |
| UF-SYN-001 | FG-32 | operator | /import-sync | memeriksa baris impor SKU | pratinjau memisahkan konflik sebelum penerapan |
| UF-TEM-001 | FG-33 | pemilik | /team | mengundang anggota dengan peran terbatas | undangan berlaku sekali dan memiliki tenggat |
| UF-POL-001 | FG-34 | pemilik | /automation-policy | menetapkan batas persetujuan pengeluaran | versi kebijakan baru berlaku untuk usulan berikutnya |
| UF-NTF-001 | FG-35 | anggota | /notifications | menandai pemberitahuan sebagai dibaca | jumlah belum dibaca berkurang sekali |
| UF-SEC-001 | FG-36 | pemilik | /settings-security | mencabut izin pemrosesan opsional | riwayat mencatat pencabutan dan tujuan pemrosesan |
| UF-BIL-001 | FG-37 | pemilik | /billing | memeriksa konsumsi kuota bulanan | sisa kuota memakai hak paket periode aktif |
| UF-SUP-001 | FG-38 | anggota | /support | membuka tiket dengan kode insiden | tiket memiliki nomor pelacakan tanpa akses otomatis ke data |
| UF-ADM-001 | FG-39 | administrator | /administration | meninjau permintaan akses dukungan terbatas | jejak audit memuat alasan dan masa berlaku akses |
| UF-PUB-002 | FG-01 | pengunjung | /help | membuka panduan penggunaan dan informasi privasi | tautan panduan dan privasi tampil tanpa sesi |
| UF-AUT-002 | FG-02 | pemilik | /auth/password/reset | meminta reset kata sandi | tautan sekali pakai dikirim ke alamat terverifikasi tanpa mengungkap apakah akun terdaftar |
| UF-ONB-002 | FG-03 | pemilik | /onboarding/profile | melengkapi profil usaha secara manual | nama, kategori, lokasi, dan target usaha tersimpan sebagai draf onboarding |
| UF-WSP-002 | FG-04 | pemilik | /workspaces/{workspace_id}/switch | berpindah ruang kerja aktif | pembacaan berikutnya memakai ruang kerja yang dipilih |
| UF-CMD-002 | FG-05 | pemilik | /command-center/period | menyimpan periode ringkasan pilihan | ringkasan menampilkan periode, zona waktu, dan sumber metrik yang dipilih |
| UF-COP-002 | FG-06 | pemilik | /copilot/answers | menjawab pertanyaan usaha dengan bukti | jawaban menyertakan rujukan sumber berwenang dan batas kepastian |
| UF-STR-002 | FG-07 | pemilik | /strategy/reviews | meninjau kemajuan strategi terhadap KPI | kemajuan dihitung dari baseline, target, dan periode yang disepakati |
| UF-MKT-002 | FG-08 | analis | /market/compare | membandingkan observasi harga pesaing | perbandingan menunjukkan produk, harga, sumber, dan waktu observasi |
| UF-CAM-002 | FG-09 | pemasar | /campaigns/{campaign_id}/approval | menyetujui kampanye sebelum penjadwalan | kampanye hanya dijadwalkan setelah tinjauan dan pemeriksaan anggaran |
| UF-SAL-002 | FG-10 | kasir | /orders/{order_id}/cancel | membatalkan pesanan sebelum pemenuhan | pesanan dibatalkan dan reservasi stok dilepas satu kali |
| UF-INB-002 | FG-11 | staf penjualan | /leads/{lead_id}/assignment | menetapkan prospek kepada staf aktif | penugasan dan riwayat perubahan tercatat |
| UF-CUS-002 | FG-12 | staf penjualan | /customers/{customer_id}/contact | memperbarui kontak pelanggan dengan persetujuan | kontak baru tersimpan dan perubahan sensitif diaudit |
| UF-PRD-002 | FG-13 | pengelola katalog | /products/{product_id}/archive | mengarsipkan produk tanpa menghapus riwayat | produk tidak tersedia untuk pesanan baru dan tetap ada di riwayat |
| UF-INV-002 | FG-14 | petugas gudang | /stock-reservations/{reservation_id}/release | melepas reservasi stok yang tidak lagi diperlukan | stok tersedia bertambah satu kali dan riwayat pergerakan tetap utuh |
| UF-PUR-002 | FG-15 | pembeli | /purchase-orders/{order_id}/receipts | mencatat penerimaan barang sebagian | jumlah diterima dan sisa pesanan pembelian tercatat terpisah |
| UF-FIN-002 | FG-16 | bendahara | /finance/income | mencatat pemasukan usaha | akun, nilai, mata uang, tanggal efektif, dan kategori tercatat di ledger |
| UF-ANA-002 | FG-17 | analis | /analytics/period-comparison | membandingkan periode yang setara | perbandingan mencantumkan periode, zona waktu, sumber, dan perubahan nilai |
| UF-TWN-002 | FG-18 | analis | /digital-twin/snapshots/compare | membandingkan snapshot usaha deterministik | selisih metrik memakai versi sumber dan waktu potong yang tercatat |
| UF-SIM-002 | FG-19 | pemilik | /sandbox/scenarios/compare | membandingkan beberapa skenario harga | proyeksi dan asumsi tampil berdampingan tanpa mengubah data operasional |
| UF-SIG-002 | FG-20 | pemilik | /alerts/{alert_id}/acknowledge | mengakui sinyal usaha yang telah ditinjau | status, alasan, aktor, dan waktu tinjau tercatat |
| UF-ACT-002 | FG-21 | manajer | /actions/{action_id}/cancel | membatalkan usulan tindakan yang belum disetujui | usulan dibatalkan dan tidak dapat masuk antrean eksekusi |
| UF-APR-002 | FG-22 | penyetuju | /approvals/{approval_id}/revision | meminta revisi atas usulan yang belum layak | usulan kembali ke status revisi dengan alasan dan versi sumber |
| UF-EXE-002 | FG-23 | operator | /executions/{execution_id}/retry | mencoba ulang langkah alur kerja yang gagal dengan aman | langkah gagal dilanjutkan tanpa mengulang langkah yang sudah selesai |
| UF-OUT-002 | FG-24 | analis | /outcomes/feedback | mencatat umpan balik atas hasil terukur | umpan balik terhubung ke jendela ukur, hasil, dan tindakan asal |
| UF-MED-002 | FG-25 | operator | /documents/{document_id}/corrections | memperbaiki hasil ekstraksi nota sebelum konfirmasi | koreksi tampil pada pratinjau sebelum disimpan |
| UF-KNO-002 | FG-26 | editor | /knowledge/documents/{document_id}/archive | mengarsipkan versi pengetahuan yang usang | versi lama tidak dipakai pada pencarian baru dan tetap dapat diaudit |
| UF-KGR-002 | FG-27 | editor | /knowledge-graph/entities/resolve | memastikan entitas produk yang ambigu | tautan graph dibuat setelah identitas dan bukti dipastikan |
| UF-MEM-002 | FG-28 | pemilik | /memory/{memory_id}/revoke | mencabut memori preferensi yang telah dikonfirmasi | memori tidak dipakai pada konteks baru dan koreksi tercatat |
| UF-PER-002 | FG-29 | anggota | /personalization/reset | mengembalikan personalisasi ke pengaturan awal | urutan kartu dan kepadatan informasi kembali ke nilai awal tanpa mengubah data usaha |
| UF-LRN-002 | FG-30 | analis | /learning/hypotheses/{hypothesis_id}/review | meninjau hipotesis perbaikan sebelum diaktifkan | hipotesis mencatat bukti, peninjau, versi kebijakan, dan keputusan |
| UF-INT-002 | FG-31 | pemilik | /integrations/{integration_id}/disconnect | memutus koneksi penyedia eksternal | rujukan kredensial dicabut dan sinkronisasi berikutnya berhenti |
| UF-SYN-002 | FG-32 | operator | /imports/{import_id}/confirm | mengonfirmasi impor sebagian setelah pratinjau | baris valid diterapkan dan baris gagal tetap tersedia untuk diperbaiki |
| UF-TEM-002 | FG-33 | pemilik | /team/members/{member_id}/remove | menghapus anggota dan mencabut akses | akses anggota berhenti dan pekerjaan aktif dialihkan dengan jejak audit |
| UF-POL-002 | FG-34 | pemilik | /automation/policies/{policy_id}/activate | mengaktifkan revisi kebijakan baru | evaluasi baru memakai revisi aktif dan keputusan lama tetap dapat diaudit |
| UF-NTF-002 | FG-35 | anggota | /notifications/preferences | mengubah preferensi pemberitahuan per kategori | hanya kategori terpilih yang dikirim dan preferensi tersimpan per pengguna |
| UF-SEC-002 | FG-36 | pemilik | /settings/consent/revoke | mencabut persetujuan pemrosesan AI opsional | pemrosesan opsional berikutnya berhenti dan status persetujuan terbaru tercatat |
| UF-BIL-002 | FG-37 | pemilik | /billing/limits | menangani kuota paket yang telah tercapai | aksi di atas kuota ditolak dengan informasi pemakaian dan pilihan paket |
| UF-SUP-002 | FG-38 | anggota | /support/tickets/{ticket_id}/redactions | menyunting rahasia dari tiket dukungan | tiket menyimpan ringkasan tersunting tanpa kredensial atau token |
| UF-ADM-002 | FG-39 | administrator | /admin/support-grants/{grant_id}/revoke | mencabut akses dukungan sementara | akses berakhir dan setiap penggunaan dapat diaudit |
| UF-AUT-003 | FG-02 | pemilik | /auth/email/verify | memverifikasi alamat email | akun aktif setelah token sekali pakai yang cocok digunakan |
| UF-AUT-004 | FG-02 | pemilik | /auth/sessions/revoke | mengakhiri sesi akun | sesi terpilih dicabut dan permintaan terlindungi berikutnya ditolak |
| UF-AUT-005 | FG-02 | pemilik | /auth/account/deactivate | menonaktifkan akun secara aman | akun tidak dapat masuk dan tindakan serta masa retensi dicatat |
| UF-AUT-006 | FG-02 | pemilik | /login | masuk dengan email dan sandi | sesi web aktif untuk pengguna dan tenant yang sama dan audit login tercatat |
| UF-SAL-003 | FG-10 | kasir | /orders/{order_id}/payments | mencatat pembayaran pesanan | pembayaran, mata uang, waktu, dan status terhubung ke pesanan yang benar |
| UF-SAL-004 | FG-10 | kasir | /orders/{order_id}/returns | mencatat retur dan pengembalian dana | retur merujuk barang yang dipenuhi dan refund tidak melebihi pembayaran tertangkap |
| UF-SAL-005 | FG-10 | kasir | /orders/{order_id}/fulfillment | mencatat pemenuhan dan pengiriman pesanan | status pemenuhan dan bukti pengiriman terhubung ke pesanan dan tenant yang sama |
| UF-INV-003 | FG-14 | petugas gudang | /stock-transfers | memindahkan stok antar lokasi | mutasi keluar dan masuk seimbang dalam satu transaksi dan riwayat tetap utuh |
| UF-INV-004 | FG-14 | petugas gudang | /stock-reconciliations | merekonsiliasi jumlah fisik dengan saldo stok | selisih menghasilkan adjustment terlacak tanpa menghapus riwayat pergerakan |

[Daftar bagian](README.md)
