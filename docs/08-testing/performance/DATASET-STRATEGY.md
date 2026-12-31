# Strategi dataset performa

Gunakan bisnis sintetis yang distribusinya mencerminkan workload yang diuji. Mulai dari 10 bisnis milik 10 `USER` independen, 10.000 produk, 100.000 order lines, dan history 90 hari untuk query analytics bila penyimpanan lokal sanggup. Tambahkan satu `ADMIN` hanya untuk workload platform. Tidak ada anggota tim atau banyak workspace per USER. Angka ini ukuran fixture awal, bukan klaim skala produksi.

Simpan seed generator, jumlah record aktual, cardinality, indeks, hot-key share, rasio baca/tulis, dan masa data. Untuk concurrency, sediakan hot key terpisah dari key kontrol. Jangan gunakan email, nama, file, atau transaksi pelanggan nyata.

Sebelum run, ukur ukuran database dan pastikan cleanup menghapus hanya schema eksperimen. Setelah run, rekonsiliasi hitungan order, saldo stok, ledger, job, dan outbox.

[Lingkungan](EXECUTION-ENVIRONMENT.md)
