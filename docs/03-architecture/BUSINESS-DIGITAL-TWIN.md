# Business digital twin

Digital twin adalah snapshot baca-saja dari keadaan usaha pada waktu potong tertentu. Snapshot menyimpan tenant, cutoff, timezone, definisi metric, versi schema, sumber, dan status kelengkapan.

Snapshot tidak ikut berubah setelah dibekukan. Perubahan koreksi menghasilkan snapshot baru yang menandai versi sebelumnya sebagai superseded tanpa menghapus histori. Perbandingan hanya sah jika definisi dan window kompatibel; perbedaan ditampilkan bila sumber tidak setara.

`FG-18` menyiapkan keadaan; `FG-19` menyalin asumsi ke scenario terisolasi. Simulasi tidak pernah memutasi katalog, saldo, transaksi, atau policy aktif.

[Daftar bagian](README.md)
