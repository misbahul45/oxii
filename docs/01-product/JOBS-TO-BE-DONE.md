# JOBS-TO-BE-DONE

Model aktif mengikuti [ADR-008](../03-architecture/TWO-ROLE-SAAS-ARCHITECTURE.md). Cerita bisnis dilakukan oleh USER terautentikasi untuk satu bisnis yang dimilikinya. Cerita platform dilakukan oleh ADMIN secara terpisah. Pelanggan, pemasok, pesaing, dan karyawan dalam cerita adalah record bisnis, bukan peran akun.

- **US-PUB-001** · pengunjung perlu membuka ringkasan produk supaya tautan pendaftaran tampil tanpa sesi.
- **US-AUT-001** · pengunjung perlu mendaftarkan email dan sandi supaya akun USER menunggu verifikasi email.
- **US-ONB-001** · USER perlu mengonfirmasi jenis usaha dan target omzet supaya profil menyimpan jawaban yang dikonfirmasi.
- **US-CMD-001** · USER perlu memilih periode ringkasan penjualan supaya kartu omzet menyertakan periode dan sumber.
- **US-COP-001** · USER perlu menanyakan kebijakan retur supaya jawaban mencantumkan kutipan dokumen aktif.
- **US-STR-001** · USER perlu menentukan target margin dan tenggat supaya rencana mencatat selisih dari margin awal.
- **US-MKT-001** · USER perlu mencatat harga pesaing beserta sumber supaya observasi menampilkan tanggal dan asal harga.
- **US-CAM-001** · USER perlu menyusun kampanye dengan batas biaya supaya draf memuat sasaran tanpa mengirim pesan.
- **US-SAL-001** · USER perlu mengonfirmasi dua unit produk dalam pesanan supaya pesanan menyimpan harga saat konfirmasi dan reservasi dua unit.
- **US-INB-001** · USER perlu menautkan percakapan ke pelanggan supaya riwayat tampil pada satu pelanggan yang dipilih.
- **US-CUS-001** · USER perlu mencatat nama dan kode pelanggan supaya kode dapat dicari dalam bisnis sendiri.
- **US-PRD-001** · USER perlu mendaftarkan SKU dan nama produk supaya produk muncul tepat sekali saat dicari lewat SKU.
- **US-INV-001** · USER perlu mencadangkan satu unit stok terakhir supaya stok tersedia nol dan stok fisik tetap satu.
- **US-PUR-001** · USER perlu mencatat pesanan pembelian ke pemasok supaya total mengikuti kuantitas dikali harga tanpa menambah stok.
- **US-FIN-001** · USER perlu membukukan pengeluaran Rp25000 supaya saldo akun berkurang tepat Rp25000.
- **US-ANA-001** · USER perlu menghitung omzet pesanan terpenuhi per hari supaya hasil mengecualikan pesanan batal.
- **US-TWN-001** · USER perlu membekukan kondisi bisnis per tanggal supaya snapshot mencatat versi metrik dan waktu potong.
- **US-SIM-001** · USER perlu menguji kenaikan harga sepuluh persen supaya selisih margin tampil tanpa mengubah harga aktif.
- **US-SIG-001** · USER perlu meninjau sinyal penurunan omzet supaya peringatan menunjukkan nilai awal dan selisih.
- **US-ACT-001** · USER perlu meninjau usulan perubahan harga dari AI beserta alasan supaya usulan berversi menunggu keputusan tanpa efek eksternal.
- **US-APR-001** · USER perlu mengonfirmasi atau menolak payload usulan yang ditampilkan supaya keputusan terikat pada versi payload dan identitas USER.
- **US-EXE-001** · USER perlu memantau eksekusi usulan yang dikonfirmasi supaya sistem mencatat satu pekerjaan dan bukti hasil untuk versi tersebut hanya setelah otorisasi valid.
- **US-OUT-001** · USER perlu membandingkan hasil tindakan dengan target supaya evaluasi mencatat selisih dan jendela pengukuran.
- **US-MED-001** · USER perlu mengunggah foto nota supaya pratinjau menunggu konfirmasi tanpa pembukuan.
- **US-KNO-001** · USER perlu menerbitkan revisi panduan retur supaya pencarian mengutip versi yang diterbitkan.
- **US-KGR-001** · USER perlu menautkan produk ke sumber pengetahuan supaya relasi menyertakan bukti yang dapat dibuka.
- **US-MEM-001** · USER perlu mengonfirmasi preferensi dengan bukti supaya memori dapat ditinjau dan dicabut.
- **US-PER-001** · USER perlu memilih urutan kartu ringkasan supaya urutan tersimpan hanya untuk akun sendiri.
- **US-LRN-001** · USER perlu mencatat hipotesis dari evaluasi supaya hipotesis menautkan bukti tanpa mengubah kebijakan aktif.
- **US-INT-001** · USER perlu mengizinkan koneksi baca katalog supaya koneksi mencatat cakupan dan waktu persetujuan.
- **US-SYN-001** · USER perlu memeriksa baris impor SKU supaya pratinjau memisahkan konflik sebelum penerapan.
- **US-POL-001** · USER perlu menetapkan batas risiko pengeluaran supaya versi kebijakan baru berlaku untuk usulan berikutnya.
- **US-NTF-001** · USER perlu menandai pemberitahuan sebagai dibaca supaya jumlah belum dibaca berkurang sekali.
- **US-SEC-001** · USER perlu mencabut izin pemrosesan opsional supaya riwayat mencatat pencabutan dan tujuan pemrosesan.
- **US-BIL-001** · USER perlu memeriksa konsumsi kuota bulanan supaya sisa kuota memakai hak paket periode aktif.
- **US-SUP-001** · USER perlu membuka tiket dengan kode insiden supaya tiket memiliki nomor pelacakan tanpa akses otomatis ke data.
- **US-ADM-001** · ADMIN perlu meninjau permintaan akses dukungan terbatas supaya jejak audit memuat alasan dan masa berlaku akses.
- **US-PUB-002** · pengunjung perlu membuka panduan penggunaan dan informasi privasi supaya tautan panduan dan privasi tampil tanpa sesi.
- **US-AUT-002** · USER perlu meminta reset kata sandi supaya tautan sekali pakai dikirim ke alamat terverifikasi tanpa mengungkap apakah akun terdaftar.
- **US-ONB-002** · USER perlu melengkapi profil usaha secara manual supaya nama, kategori, lokasi, dan target usaha tersimpan sebagai draf onboarding.
- **US-CMD-002** · USER perlu menyimpan periode ringkasan pilihan supaya ringkasan menampilkan periode, zona waktu, dan sumber metrik yang dipilih.
- **US-COP-002** · USER perlu menjawab pertanyaan usaha dengan bukti supaya jawaban menyertakan rujukan sumber berwenang dan batas kepastian.
- **US-STR-002** · USER perlu meninjau kemajuan strategi terhadap KPI supaya kemajuan dihitung dari baseline, target, dan periode yang disepakati.
- **US-MKT-002** · USER perlu membandingkan observasi harga pesaing supaya perbandingan menunjukkan produk, harga, sumber, dan waktu observasi.
- **US-CAM-002** · USER perlu meninjau kampanye sebelum penjadwalan supaya kampanye hanya dijadwalkan setelah pemeriksaan anggaran dan konfirmasi USER.
- **US-SAL-002** · USER perlu membatalkan pesanan sebelum pemenuhan supaya pesanan dibatalkan dan reservasi stok dilepas satu kali.
Arsip ADR-008. **US-INB-002** dipensiunkan. Tidak ada penugasan prospek kepada anggota bisnis.
- **US-CUS-002** · USER perlu memperbarui kontak pelanggan setelah konfirmasi supaya kontak baru tersimpan dan perubahan sensitif diaudit.
- **US-PRD-002** · USER perlu mengarsipkan produk tanpa menghapus riwayat supaya produk tidak tersedia untuk pesanan baru dan tetap ada di riwayat.
- **US-INV-002** · USER perlu melepas reservasi stok yang tidak lagi diperlukan supaya stok tersedia bertambah satu kali dan riwayat pergerakan tetap utuh.
- **US-PUR-002** · USER perlu mencatat penerimaan barang sebagian supaya jumlah diterima dan sisa pesanan pembelian tercatat terpisah.
- **US-FIN-002** · USER perlu mencatat pemasukan usaha supaya akun, nilai, mata uang, tanggal efektif, dan kategori tercatat di ledger.
- **US-ANA-002** · USER perlu membandingkan periode yang setara supaya perbandingan mencantumkan periode, zona waktu, sumber, dan perubahan nilai.
- **US-TWN-002** · USER perlu membandingkan snapshot usaha deterministik supaya selisih metrik memakai versi sumber dan waktu potong yang tercatat.
- **US-SIM-002** · USER perlu membandingkan beberapa skenario harga supaya proyeksi dan asumsi tampil berdampingan tanpa mengubah data operasional.
- **US-SIG-002** · USER perlu mengakui sinyal usaha yang telah ditinjau supaya status, alasan, aktor, dan waktu tinjau tercatat.
- **US-ACT-002** · USER perlu membatalkan usulan tindakan yang belum dikonfirmasi supaya usulan dibatalkan dan tidak dapat masuk antrean eksekusi.
- **US-APR-002** · USER perlu menolak atau meminta revisi atas usulan yang belum layak supaya usulan kembali ke status revisi dengan alasan dan versi sumber tanpa eksekusi.
- **US-EXE-002** · USER perlu meminta percobaan ulang langkah alur kerja yang gagal dengan aman supaya sistem melanjutkan langkah gagal tanpa mengulang langkah yang sudah selesai.
- **US-OUT-002** · USER perlu mencatat umpan balik atas hasil terukur supaya umpan balik terhubung ke jendela ukur, hasil, dan tindakan asal.
- **US-MED-002** · USER perlu memperbaiki hasil ekstraksi nota sebelum konfirmasi supaya koreksi tampil pada pratinjau sebelum disimpan.
- **US-KNO-002** · USER perlu mengarsipkan versi pengetahuan yang usang supaya versi lama tidak dipakai pada pencarian baru dan tetap dapat diaudit.
- **US-KGR-002** · USER perlu memastikan entitas produk yang ambigu supaya tautan graph dibuat setelah identitas dan bukti dipastikan.
- **US-MEM-002** · USER perlu mencabut memori preferensi yang telah dikonfirmasi supaya memori tidak dipakai pada konteks baru dan koreksi tercatat.
- **US-PER-002** · USER perlu mengembalikan personalisasi ke pengaturan awal supaya urutan kartu dan kepadatan informasi kembali ke nilai awal tanpa mengubah data usaha.
- **US-LRN-002** · USER perlu meninjau hipotesis perbaikan sebelum diaktifkan supaya hipotesis mencatat bukti, peninjau, versi kebijakan, dan keputusan.
- **US-INT-002** · USER perlu memutus koneksi penyedia eksternal supaya rujukan kredensial dicabut dan sinkronisasi berikutnya berhenti.
- **US-SYN-002** · USER perlu mengonfirmasi impor sebagian setelah pratinjau supaya baris valid diterapkan dan baris gagal tetap tersedia untuk diperbaiki.
- **US-POL-002** · USER perlu mengaktifkan revisi kebijakan baru supaya evaluasi baru memakai revisi aktif dan keputusan lama tetap dapat diaudit.
- **US-NTF-002** · USER perlu mengubah preferensi pemberitahuan per kategori supaya hanya kategori terpilih yang dikirim dan preferensi tersimpan per pengguna.
- **US-SEC-002** · USER perlu mencabut persetujuan pemrosesan AI opsional supaya pemrosesan opsional berikutnya berhenti dan status persetujuan terbaru tercatat.
- **US-BIL-002** · USER perlu menangani kuota paket yang telah tercapai supaya aksi di atas kuota ditolak dengan informasi pemakaian dan pilihan paket.
- **US-SUP-002** · USER perlu menyunting rahasia dari tiket dukungan supaya tiket menyimpan ringkasan tersunting tanpa kredensial atau token.
- **US-ADM-002** · ADMIN perlu mencabut akses dukungan sementara supaya akses berakhir dan setiap penggunaan dapat diaudit.
- **US-AUT-003** · USER perlu memverifikasi alamat email supaya akun aktif setelah token sekali pakai yang cocok digunakan.
- **US-AUT-004** · USER perlu mengakhiri sesi akun supaya sesi terpilih dicabut dan permintaan terlindungi berikutnya ditolak.
- **US-AUT-005** · USER perlu menonaktifkan akun secara aman supaya akun tidak dapat masuk dan tindakan serta masa retensi dicatat.
- **US-SAL-003** · USER perlu mencatat pembayaran pesanan supaya pembayaran, mata uang, waktu, dan status terhubung ke pesanan yang benar.
- **US-SAL-004** · USER perlu mencatat retur dan pengembalian dana supaya retur merujuk barang yang dipenuhi dan refund tidak melebihi pembayaran tertangkap.
- **US-SAL-005** · USER perlu mencatat pemenuhan dan pengiriman pesanan supaya status pemenuhan dan bukti pengiriman terhubung ke pesanan dan tenant yang sama.
- **US-INV-003** · USER perlu memindahkan stok antar lokasi supaya mutasi keluar dan masuk seimbang dalam satu transaksi dan riwayat tetap utuh.
- **US-INV-004** · USER perlu merekonsiliasi jumlah fisik dengan saldo stok supaya selisih menghasilkan adjustment terlacak tanpa menghapus riwayat pergerakan.
- **US-AUT-006** · USER perlu masuk dengan email dan sandi supaya sesi web aktif untuk pengguna dan bisnis yang sama dan audit login tercatat.

## Cerita yang tidak lagi aktif

**US-WSP-001**, **US-WSP-002**, **US-TEM-001**, dan **US-TEM-002** tidak lagi menjadi kebutuhan produk aktif. ADR-008 menghapus pemilihan dan perpindahan workspace, undangan tim, keanggotaan bisnis, serta penetapan peran bisnis. ID tersebut hanya dipertahankan sebagai referensi migrasi di dokumen historis.

[Daftar bagian](README.md)

## Cerita tambahan ADR-008

- **US-IDN-001** · USER · Registrasi USER dan migrasi peran. ADMIN hanya melalui provisioning internal, anggota lama tanpa kepemilikan dikarantina.
- **US-SES-001** · USER · Migrasi sesi dan seed dua akun. Token lama ditolak dan seed berulang tidak membuat bisnis tambahan.
- **US-BIZ-001** · USER · Provisioning dan resolusi bisnis tunggal. Dua registrasi serentak menghasilkan satu bisnis, akses silang ditolak.
- **US-PRF-001** · USER · Bisnis Saya dan navigasi USER. Profil tersimpan tanpa pemilih slug, undangan dan rute ganti bisnis ditutup.
- **US-ISO-001** · USER · Migrasi kepemilikan dan RLS. Konflik multi-bisnis masuk karantina, transaksi lama utuh dan RLS menolak akun kedua.
- **US-PLN-001** · ADMIN · Kelola paket dan hak fitur. Versi harga lama tetap dapat diaudit dan paket tidak mengubah peran.
- **US-SUB-001** · USER · Terapkan siklus langganan. Periode aktif tidak bertumpuk dan perubahan paket berlaku pada waktu efektif.
- **US-PAY-001** · USER · Verifikasi checkout dan faktur. Callback sah ganda atau terlambat tidak menggandakan pembayaran.
- **US-MTR-001** · USER · Reservasi dan pencatatan kuota. Permintaan serentak tidak melampaui batas dan retry dihitung sekali.
- **US-ACC-001** · ADMIN · Navigasi ADMIN dan pengelolaan akun. Suspensi mencabut sesi dan pemulihan tercatat tanpa akses isi bisnis.
- **US-ADJ-001** · ADMIN · Koreksi langganan dan audit administratif. Perubahan menyimpan alasan, nilai sebelum dan sesudah serta pelaku.
- **US-TKT-001** · ADMIN · Balas tiket USER sebagai ADMIN. Hanya pembuka tiket dapat membaca balasan dan lampiran telah disaring.
- **US-CTX-001** · USER · Validasi konteks eksekusi agen. Tolak ADMIN, akun nonaktif, bisnis asing, hak AI kosong dan kuota habis sebelum memanggil model.
- **US-EVL-001** · USER · Regresi orkestrasi dan evaluasi AI. Uji isolasi dua akun, batas iterasi, abstensi tanpa sumber dan pencegahan eksekusi mandiri.
