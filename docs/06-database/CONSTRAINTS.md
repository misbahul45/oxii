# CONSTRAINTS

Harga dan nilai kas IDR memakai `NUMERIC(20,0)` dalam Rupiah utuh. Kalkulasi pecahan harus memakai aturan pembulatan bisnis eksplisit, setengah menjauh dari nol, sebelum simpan. Jangan memakai floating point untuk uang. Timestamp disimpan UTC dengan `TIMESTAMPTZ` dan dipresentasikan dalam `Asia/Jakarta` di batas aplikasi.

Kuantitas memakai `NUMERIC(18,3)`. Input dengan presisi lebih dari tiga desimal ditolak, bukan dibulatkan diam-diam. CHECK saldo menetapkan `quantity >= reserved AND reserved >= 0`; transaksi reservasi wajib juga memastikan saldo mencukupi.

Semua FK yang menghubungkan baris tenant menggunakan `(tenant_id, id)` di kedua sisi. Unique business key selalu mencakup `tenant_id`. Nilai status dibatasi CHECK pada himpunan eksplisit dan kolom status tidak menerima string bebas. Foreign key dan unique constraints adalah penjaga integritas utama, bukan validasi aplikasi saja.

JSONB hanya dibolehkan untuk payload/snapshot yang terversi, metadata terbatas, atau struktur provider yang bentuknya eksternal. Data yang perlu FK, unik, filter konsisten, atau laporan harus menjadi kolom relasional. Constraint yang melibatkan beberapa tabel dijaga lewat FK gabungan atau transaksi, tidak lewat trigger tersembunyi.

[Daftar bagian](README.md)
