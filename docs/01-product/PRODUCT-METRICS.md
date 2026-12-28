# Metrik produk

Metrik produk menilai apakah pengguna mencapai hasil dengan aman. Metrik bisnis tenant tetap terpisah dan tidak boleh masuk agregat produk tanpa dasar izin dan kebijakan privasi.

| Metrik | Definisi | Pemilah wajib |
|---|---|---|
| Aktivasi | tenant yang mengonfirmasi profil dan menyelesaikan transaksi pertama dalam kohor pendaftaran ÷ tenant terdaftar pada kohor itu | sumber demo, kanal, tahap onboarding |
| Waktu ke hasil pertama | median waktu dari workspace aktif ke transaksi atau laporan pertama yang lolos validasi | jenis usaha, kelengkapan data |
| Penggunaan insight bersumber | insight yang dibuka dengan sumber yang valid ÷ insight yang ditampilkan | fitur, versi metric, ada/tidaknya sumber |
| Keputusan terukur | aksi yang punya baseline, target, jendela ukur dan hasil dibandingkan ÷ aksi yang dieksekusi | jenis aksi, status atribusi |
| Kegagalan aksi | aksi yang gagal atau masuk status tidak pasti ÷ aksi yang dimulai | provider, sebab, percobaan ulang |
| Pelanggaran izin | percobaan akses/aksi yang ditolak oleh otorisasi | kategori izin dan endpoint, tanpa payload sensitif |

Catat event dan definisi denominator sebelum dashboard mengeluarkan angka. Jangan campur akun demo dengan cohort produksi. Untuk setiap laporan nyatakan periode, timezone, data yang hilang, dan jumlah sampel.

[Daftar bagian](README.md)
