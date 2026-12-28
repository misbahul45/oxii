# Alur lintas domain

1. **Aktivasi.** Identity membuat akun dan tenant; onboarding menyimpan profil yang dikonfirmasi; workspace mengembalikan konteks tenant aktif.
2. **Produk ke omzet.** Catalog menyediakan produk dan harga; Sales menyimpan order; Inventory mereservasi dan mengonsumsi stok; Finance mencatat uang dengan bukti; Analytics membangun proyeksi dari data committed.
3. **Pengadaan.** Inventory memberi sinyal kebutuhan; Procurement membuat purchase order; penerimaan barang memicu mutasi stok; Finance mencatat kewajiban bila transaksi perlu dibukukan.
4. **Knowledge ke jawaban.** Knowledge memvalidasi dan menerbitkan versi; retrieval memfilter tenant dan status; AI merangkum kutipan aktif atau abstain.
5. **Sinyal ke aksi.** Analytics dan knowledge memberi bukti; AI membuat proposal; Governance memeriksa policy dan persetujuan; Execution memvalidasi ulang; Outcome membandingkan hasil dengan target.
6. **Impor dan rekonsiliasi.** Import memvalidasi baris ke staging; operator menyelesaikan konflik; service menerapkan batch idempoten; ringkasan membandingkan jumlah diterima dan ditolak.

Gunakan [workflow user](../05-userflows/CROSS-MODULE-FLOWS.md) untuk aktor dan pemulihan. Dokumen ini menentukan kepemilikan domain dan titik commit.

[Daftar bagian](README.md)
