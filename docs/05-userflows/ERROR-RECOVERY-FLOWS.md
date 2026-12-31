# Pemulihan per alur

Tabel di bawah adalah baseline historis untuk 87 kondisi error. [Registry alur](../registry/user-flows.json) tetap menjadi sumber canonical. Gunakan [state dan pemulihan dua peran](TWO-ROLE-USER-FLOWS.md) sebagai acuan target.

Pemulihan untuk `UF-WSP-001`, `UF-WSP-002`, `UF-TEM-001`, `UF-TEM-002`, dan `UF-INB-002` tidak lagi berlaku karena flow terkait retired. Respons lain tetap merupakan usulan sampai dibuktikan oleh aplikasi.

| id | feature | error | recovery |
|---|---|---|---|
| UF-PUB-001 | FG-01 | tautan tujuan tidak tersedia | Periksa penyebab (tautan tujuan tidak tersedia), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-AUT-001 | FG-02 | email sudah terdaftar | Periksa penyebab (email sudah terdaftar), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-ONB-001 | FG-03 | target omzet negatif | Periksa penyebab (target omzet negatif), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-WSP-001 | FG-04 | keanggotaan dicabut | Periksa penyebab (keanggotaan dicabut), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-CMD-001 | FG-05 | periode terbalik | Periksa penyebab (periode terbalik), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-COP-001 | FG-06 | dokumen rujukan sudah dicabut | Periksa penyebab (dokumen rujukan sudah dicabut), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-STR-001 | FG-07 | tenggat sudah lewat | Periksa penyebab (tenggat sudah lewat), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-MKT-001 | FG-08 | sumber tidak diberikan | Periksa penyebab (sumber tidak diberikan), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-CAM-001 | FG-09 | biaya melebihi batas | Periksa penyebab (biaya melebihi batas), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-SAL-001 | FG-10 | kuantitas diminta melebihi stok tersedia | Tampilkan stok tersedia dan jangan ubah pesanan atau stok; kasir dapat mengubah kuantitas lalu mengirim permintaan baru. |
| UF-INB-001 | FG-11 | nomor cocok dengan dua pelanggan | Periksa penyebab (nomor cocok dengan dua pelanggan), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-CUS-001 | FG-12 | kode pelanggan telah dipakai | Periksa penyebab (kode pelanggan telah dipakai), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-PRD-001 | FG-13 | SKU sudah digunakan | Periksa penyebab (SKU sudah digunakan), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-INV-001 | FG-14 | stok telah dicadangkan pesanan lain | Periksa penyebab (stok telah dicadangkan pesanan lain), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-PUR-001 | FG-15 | kuantitas bernilai nol | Periksa penyebab (kuantitas bernilai nol), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-FIN-001 | FG-16 | referensi transaksi telah dibukukan | Periksa penyebab (referensi transaksi telah dibukukan), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-ANA-001 | FG-17 | zona waktu usaha belum ditetapkan | Periksa penyebab (zona waktu usaha belum ditetapkan), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-TWN-001 | FG-18 | metrik berasal dari periode berbeda | Periksa penyebab (metrik berasal dari periode berbeda), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-SIM-001 | FG-19 | biaya dasar tidak diketahui | Periksa penyebab (biaya dasar tidak diketahui), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-SIG-001 | FG-20 | periode pembanding kosong | Periksa penyebab (periode pembanding kosong), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-ACT-001 | FG-21 | harga usulan negatif | Periksa penyebab (harga usulan negatif), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-APR-001 | FG-22 | versi berubah saat ditinjau | Periksa penyebab (versi berubah saat ditinjau), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-EXE-001 | FG-23 | persetujuan kedaluwarsa | Periksa penyebab (persetujuan kedaluwarsa), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-OUT-001 | FG-24 | jendela pengukuran belum selesai | Periksa penyebab (jendela pengukuran belum selesai), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-MED-001 | FG-25 | isi berkas berbeda dari tipe deklarasi | Periksa penyebab (isi berkas berbeda dari tipe deklarasi), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-KNO-001 | FG-26 | dokumen sumber kosong | Periksa penyebab (dokumen sumber kosong), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-KGR-001 | FG-27 | simpul tujuan sudah diarsipkan | Periksa penyebab (simpul tujuan sudah diarsipkan), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-MEM-001 | FG-28 | bukti tidak lagi tersedia | Periksa penyebab (bukti tidak lagi tersedia), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-PER-001 | FG-29 | kartu tidak diizinkan | Periksa penyebab (kartu tidak diizinkan), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-LRN-001 | FG-30 | evaluasi belum lengkap | Periksa penyebab (evaluasi belum lengkap), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-INT-001 | FG-31 | penyedia meminta izin tulis | Periksa penyebab (penyedia meminta izin tulis), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-SYN-001 | FG-32 | kolom SKU hilang | Periksa penyebab (kolom SKU hilang), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-TEM-001 | FG-33 | penerima sudah menjadi anggota | Periksa penyebab (penerima sudah menjadi anggota), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-POL-001 | FG-34 | nilai ambang negatif | Periksa penyebab (nilai ambang negatif), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-NTF-001 | FG-35 | pemberitahuan milik akun lain | Periksa penyebab (pemberitahuan milik akun lain), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-SEC-001 | FG-36 | tujuan pemrosesan tidak dikenal | Periksa penyebab (tujuan pemrosesan tidak dikenal), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-BIL-001 | FG-37 | periode langganan tumpang tindih | Periksa penyebab (periode langganan tumpang tindih), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-SUP-001 | FG-38 | lampiran mengandung rahasia | Periksa penyebab (lampiran mengandung rahasia), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-ADM-001 | FG-39 | persetujuan pemilik tidak ada | Periksa penyebab (persetujuan pemilik tidak ada), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah. |
| UF-PUB-002 | FG-01 | tautan bantuan publik tidak tersedia | Jika tautan bantuan publik tidak tersedia, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-AUT-002 | FG-02 | alamat belum terverifikasi atau batas permintaan tercapai | Respons tetap generik; hanya kirim ke alamat terverifikasi, token one-time dengan expiry, rate limit, dan operasi idempoten. |
| UF-ONB-002 | FG-03 | lokasi wajib kosong atau target tidak valid | Jika lokasi wajib kosong atau target tidak valid, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-WSP-002 | FG-04 | slug tidak dikenal atau keanggotaan telah dicabut | Jika slug tidak dikenal atau keanggotaan telah dicabut, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-CMD-002 | FG-05 | rentang tanggal terbalik atau sumber data belum lengkap | Jika rentang tanggal terbalik atau sumber data belum lengkap, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-COP-002 | FG-06 | sumber tidak tersedia atau bertentangan | Jika sumber tidak tersedia atau bertentangan, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-STR-002 | FG-07 | baseline atau periode ukur tidak tersedia | Jika baseline atau periode ukur tidak tersedia, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-MKT-002 | FG-08 | produk pembanding atau sumber tidak dapat diverifikasi | Jika produk pembanding atau sumber tidak dapat diverifikasi, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-CAM-002 | FG-09 | anggaran terlampaui atau konten belum ditinjau | Jika anggaran terlampaui atau konten belum ditinjau, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-SAL-002 | FG-10 | pesanan sudah dipenuhi atau dibatalkan | Sales hanya membatalkan sebelum fulfilled dan meminta Inventory melepas reservation ID satu kali; Sales tidak memutasi saldo stok langsung. |
| UF-INB-002 | FG-11 | staf tidak aktif atau tidak berwenang | Jika staf tidak aktif atau tidak berwenang, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-CUS-002 | FG-12 | kontak duplikat atau tidak valid | Jika kontak duplikat atau tidak valid, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-PRD-002 | FG-13 | pesanan terbuka atau reservasi masih merujuk produk | Jika pesanan terbuka atau reservasi masih merujuk produk, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-INV-002 | FG-14 | reservasi telah dipenuhi atau sudah dilepas | Gunakan reservation ID dan Idempotency-Key. Hanya status pending dapat dilepas; consumed/released menjadi konflik tanpa menambah available quantity. |
| UF-PUR-002 | FG-15 | jumlah diterima melebihi jumlah pesanan | Jika jumlah diterima melebihi jumlah pesanan, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-FIN-002 | FG-16 | nilai tidak positif atau mata uang tidak didukung | Jika nilai tidak positif atau mata uang tidak didukung, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-ANA-002 | FG-17 | periode atau definisi KPI tidak dapat dibandingkan | Jika periode atau definisi KPI tidak dapat dibandingkan, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-TWN-002 | FG-18 | snapshot berasal dari tenant atau definisi metrik berbeda | Jika snapshot berasal dari tenant atau definisi metrik berbeda, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-SIM-002 | FG-19 | asumsi tidak lengkap atau baseline kedaluwarsa | Jika asumsi tidak lengkap atau baseline kedaluwarsa, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-SIG-002 | FG-20 | sinyal sudah ditutup atau versi bukti berubah | Jika sinyal sudah ditutup atau versi bukti berubah, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-ACT-002 | FG-21 | usulan sudah disetujui atau dijalankan | Jika usulan sudah disetujui atau dijalankan, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-APR-002 | FG-22 | aktor bukan penyetuju atau usulan kedaluwarsa | Jika aktor bukan penyetuju atau usulan kedaluwarsa, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-EXE-002 | FG-23 | lease dimiliki worker lain atau batas percobaan tercapai | Jika lease dimiliki worker lain atau batas percobaan tercapai, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-OUT-002 | FG-24 | jendela ukur masih terbuka atau hasil belum diverifikasi | Jika jendela ukur masih terbuka atau hasil belum diverifikasi, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-MED-002 | FG-25 | berkas tidak terbaca atau keyakinan di bawah ambang | Jika berkas tidak terbaca atau keyakinan di bawah ambang, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-KNO-002 | FG-26 | dokumen tidak memiliki versi aktif lain | Jika dokumen tidak memiliki versi aktif lain, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-KGR-002 | FG-27 | entitas kandidat tidak dapat dibedakan | Jika entitas kandidat tidak dapat dibedakan, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-MEM-002 | FG-28 | aktor tidak memiliki izin atau versi memori berubah | Jika aktor tidak memiliki izin atau versi memori berubah, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-PER-002 | FG-29 | kunci preferensi tidak dikenal atau skema profil berubah | Jika kunci preferensi tidak dikenal atau skema profil berubah, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-LRN-002 | FG-30 | bukti tidak cukup atau perubahan kebijakan belum disetujui | Jika bukti tidak cukup atau perubahan kebijakan belum disetujui, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-INT-002 | FG-31 | sinkronisasi aktif belum berhenti dengan aman | Jika sinkronisasi aktif belum berhenti dengan aman, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-SYN-002 | FG-32 | pemetaan berubah setelah pratinjau atau ada konflik duplikat | Jika pemetaan berubah setelah pratinjau atau ada konflik duplikat, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-TEM-002 | FG-33 | anggota pemilik tunggal atau pekerjaan penting belum dialihkan | Jika anggota pemilik tunggal atau pekerjaan penting belum dialihkan, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-POL-002 | FG-34 | revisi tidak valid atau penyetuju tidak berwenang | Jika revisi tidak valid atau penyetuju tidak berwenang, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-NTF-002 | FG-35 | kategori tidak dikenal atau kanal tidak tersedia | Jika kategori tidak dikenal atau kanal tidak tersedia, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-SEC-002 | FG-36 | peminta bukan pemilik data yang berwenang | Jika peminta bukan pemilik data yang berwenang, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-BIL-002 | FG-37 | meter periode atau hak paket tidak tersedia | Jika meter periode atau hak paket tidak tersedia, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-SUP-002 | FG-38 | rahasia masih ada di lampiran atau isi tiket | Jika rahasia masih ada di lampiran atau isi tiket, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-ADM-002 | FG-39 | grant tidak cocok dengan permintaan atau sesi operator masih aktif | Jika grant tidak cocok dengan permintaan atau sesi operator masih aktif, kondisi sebelum operasi tetap utuh. Jelaskan penyebabnya dan perbaiki sumber sebelum mencoba ulang. |
| UF-AUT-003 | FG-02 | token kedaluwarsa, sudah dipakai, atau tidak cocok | Jika token kedaluwarsa, sudah dipakai, atau tidak cocok, pertahankan data sebelumnya dan jelaskan alasan penolakan. Tampilkan sumber versi terbaru sebelum percobaan baru. |
| UF-AUT-004 | FG-02 | sesi sudah dicabut atau bukan milik aktor | Jika sesi sudah dicabut atau bukan milik aktor, pertahankan data sebelumnya dan jelaskan alasan penolakan. Tampilkan sumber versi terbaru sebelum percobaan baru. |
| UF-AUT-005 | FG-02 | akun masih menjadi pemilik tunggal workspace aktif | Jika akun masih menjadi pemilik tunggal workspace aktif, pertahankan data sebelumnya dan jelaskan alasan penolakan. Tampilkan sumber versi terbaru sebelum percobaan baru. |
| UF-AUT-006 | FG-02 | kredensial salah atau akun dan tenant tidak aktif | Tampilkan respons kredensial generik tanpa mengungkap status akun. Periksa konfigurasi autentikasi dan status dari sumber otoritatif sebelum percobaan baru. |
| UF-SAL-003 | FG-10 | jumlah atau mata uang tidak cocok dengan saldo pesanan | Jika jumlah atau mata uang tidak cocok dengan saldo pesanan, pertahankan data sebelumnya dan jelaskan alasan penolakan. Tampilkan sumber versi terbaru sebelum percobaan baru. |
| UF-SAL-004 | FG-10 | barang belum dipenuhi atau refund melebihi nilai yang dibayar | Jika barang belum dipenuhi atau refund melebihi nilai yang dibayar, pertahankan data sebelumnya dan jelaskan alasan penolakan. Tampilkan sumber versi terbaru sebelum percobaan baru. |
| UF-SAL-005 | FG-10 | pesanan belum dibayar sesuai syarat atau sudah selesai | Jika pesanan belum dibayar sesuai syarat atau sudah selesai, pertahankan data sebelumnya dan jelaskan alasan penolakan. Tampilkan sumber versi terbaru sebelum percobaan baru. |
| UF-INV-003 | FG-14 | lokasi tujuan tidak aktif atau stok tersedia tidak cukup | Jika lokasi tujuan tidak aktif atau stok tersedia tidak cukup, pertahankan data sebelumnya dan jelaskan alasan penolakan. Tampilkan sumber versi terbaru sebelum percobaan baru. |
| UF-INV-004 | FG-14 | hitung fisik belum disetujui atau saldo berubah sejak pembacaan | Jika hitung fisik belum disetujui atau saldo berubah sejak pembacaan, pertahankan data sebelumnya dan jelaskan alasan penolakan. Tampilkan sumber versi terbaru sebelum percobaan baru. |

Untuk seluruh alur, simpan input pengguna yang aman sebagai draft bila memungkinkan. Jangan mengulang mutasi otomatis setelah timeout kecuali operasi idempoten dan hasil sebelumnya sudah direkonsiliasi.

[Daftar bagian](README.md)
