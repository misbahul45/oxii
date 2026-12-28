# Tingkat kematangan usaha

Tingkat kematangan menjelaskan kesiapan data dan kecocokan pengalaman. Tingkat tidak mengunci fitur manual yang relevan. Pengguna boleh membuka katalog, pencatatan transaksi, impor, atau laporan manual sesuai izin tanpa harus melewati tingkat yang tidak berkaitan.

| Level | Nama | Masuk ketika | Keluar ketika | Kapabilitas yang cocok |
|---|---|---|---|---|
| 0 | Initial Setup | tenant aktif, profil minimum, belum ada histori yang dapat dipercaya | profil terkonfirmasi dan pengguna mulai memiliki catatan produk/transaksi | onboarding terpandu, input manual, tujuan dasar |
| 1 | Digital Foundation | profil tersedia dan operasi mulai dicatat | katalog, pelanggan, order, stok dasar, dan transaksi memiliki histori yang lolos validasi | CRUD operasional, impor berpratinjau, validasi duplikasi |
| 2 | Operational Visibility | sumber operasi sudah konsisten untuk rentang waktu yang dinyatakan | dashboard dan tren punya provenance, zona waktu, dan rekonsiliasi yang dapat diperiksa | dashboard, tren, visibilitas stok, laporan keuangan dasar, alert operasional |
| 3 | Assisted Intelligence | data cukup untuk pertanyaan yang dipilih dan knowledge aktif tersedia | saran menyertakan bukti/asumsi dan dapat dinilai oleh pengguna | Copilot, rekomendasi berbukti, action proposal, retrieval knowledge |
| 4 | Controlled Execution | pengguna mengaktifkan policy, approver tersedia, dan integrasi dibatasi | eksekusi, pemantauan job, audit, dan verifikasi hasil dapat diulang dengan aman | approval manusia, tool call terbatas, koordinasi task, monitoring execution |
| 5 | Adaptive Optimization | baseline, outcome historis, dan data snapshot cukup serta disetujui | perbaikan berbasis outcome lolos evaluasi offline dan review policy | digital twin, perbandingan scenario, personalisasi, rekomendasi berbasis outcome, learning terkontrol |

## Penilaian level

Level dihitung dari bukti kualitas data per capability, bukan jumlah login atau satu skor gabungan. Simpan tenant, waktu, rule, sumber evidence, hasil per dimensi, dan alasan naik/turun. Data yang kosong menghasilkan `unknown`, bukan otomatis `fail` atau `pass`.

Fitur yang tidak memerlukan capability tingkat lanjut tetap tersedia. Misalnya pencatatan order manual tidak menunggu Copilot atau simulasi. Fitur tindakan tetap memerlukan izin, approval, dan keselamatan pada semua level.

[Daftar bagian](README.md)
