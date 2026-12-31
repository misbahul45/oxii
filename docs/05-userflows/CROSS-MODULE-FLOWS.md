# Alur lintas modul

Alur berikut menjelaskan tanggung jawab dan batas persetujuan. Flow ID WF mengelompokkan journey lintas feature; setiap langkah feature tetap memakai UF/BR/API/EVT pada registry feature.

Tabel ini adalah baseline historis. Gunakan [alur lintas modul dua peran](TWO-ROLE-USER-FLOWS.md) sebagai acuan aktif. Dokumen target mensuperses workspace, membership, multi-person approval, dan pembagian actor lama yang bertentangan. `WF-001` dan `WF-012` berstatus retired pada target.

### WF-001 — Aktivasi usaha

**Aktor:** pemilik. **Hasil:** workspace aktif dengan profil usaha yang telah dikonfirmasi.

Pengunjung membuka halaman publik, mendaftar, lalu memverifikasi email. API membuat tenant dan membership pemilik setelah verifikasi. Pemilik mengisi profil dan timezone, memilih workspace, kemudian melihat dashboard dengan empty state. Jika verifikasi gagal, akun belum mendapat akses operasional. Data demo harus diberi tanda dan tidak dihitung sebagai transaksi nyata.

### WF-002 — Produk menjadi omzet

**Aktor:** operator toko. **Hasil:** order terpenuhi, stok dan ledger konsisten, omzet dapat ditelusuri.

Operator menambah produk, menetapkan harga dan stok awal, memilih customer, lalu mengonfirmasi order. Service menyimpan harga snapshot dan mereservasi unit secara atomik/idempoten. Pemenuhan memakai mutasi stok yang terpisah. Finance mencatat transaksi hanya setelah bukti uang ada. Analytics membaca committed records dan menunjukkan window serta sumber. Jika stok kurang, order tetap draft dan tidak ada ledger.

### WF-003 — Pengadaan ulang stok

**Aktor:** manajer dan penyetuju. **Hasil:** receipt menambah stok setelah barang diterima.

Manajer meninjau saldo dan histori, menentukan kuantitas, vendor, biaya, dan alasan. Policy menentukan apakah approval perlu. Approver memeriksa proposal berversi. Executor hanya membuat purchase order untuk versi yang disetujui. Petugas mencatat receipt; inventory menambah stok saat receipt valid. Timeout provider/hasil tidak diketahui masuk rekonsiliasi, bukan retry buta.

### WF-004 — Lead menjadi pelanggan

**Aktor:** staf penjualan. **Hasil:** percakapan tertaut ke customer yang dipilih tanpa menggabungkan identitas ambigu.

Staf mencatat lead/percakapan, memeriksa hasil pencarian, lalu memilih customer yang tepat atau membuat customer baru. Jika dua contact cocok, sistem menahan tautan dan meminta disambiguasi. Order atau follow-up memakai customer ID dalam tenant yang sama. Penggabungan histori memerlukan aksi terpisah dengan audit.

### WF-005 — Kampanye dibantu AI

**Aktor:** pemasar. **Hasil:** campaign draft yang dapat ditinjau; belum mengirim pesan.

Pemasar menetapkan tujuan, budget, audience, dan jangka waktu. AI mengambil data produk yang diizinkan dan menyusun draft dengan sumber. Service memvalidasi batas biaya dan policy. Pemasar mengedit isi; approver memeriksa jika tindakan/biaya memerlukan izin. Pengiriman eksternal tetap terpisah dari draft dan memakai provider capability yang diotorisasi.

### WF-006 — Strategi usaha

**Aktor:** pemilik/manajer. **Hasil:** alternatif dengan asumsi dan dampak yang dapat dibandingkan.

Pengguna menyatakan target, horizon, dan baseline. Sistem mengambil data tenant yang relevan, menghitung metric deterministik, dan menghasilkan opsi. Pengguna membandingkan scenario terisolasi dan menyimpan pilihan sebagai proposal. Angka yang dasar biayanya hilang diberi status tidak diketahui. Pemilihan strategi tidak mengubah data aktif.

### WF-007 — Dokumen menjadi jawaban bersumber

**Aktor:** editor dan pembaca berizin. **Hasil:** retrieval hanya merujuk versi aktif tenant.

Editor mengunggah file. Boundary memeriksa ukuran, MIME aktual, dan parser. Sistem menunjukkan pratinjau ekstraksi; editor mengonfirmasi penerbitan versi baru. Pembaca mengajukan pertanyaan. Retrieval memfilter tenant, izin, dan status sebelum mencari. AI menyertakan kutipan atau abstain. Dokumen yang revoked tidak dapat menjadi sumber jawaban baru.

### WF-008 — Koreksi transaksi keuangan

**Aktor:** bendahara dan approver sesuai policy. **Hasil:** catatan salah dikoreksi dengan jejak yang tidak dihapus.

Bendahara mencari referensi dan bukti transaksi, menjelaskan kesalahan, lalu membuat reversal/adjustment. Service menolak duplicate reference dan menghitung dampak pada saldo. Koreksi berisiko memerlukan approval. Analytics menghitung ulang snapshot turunan dan menandai snapshot lama superseded.

### WF-009 — Revisi approval

**Aktor:** pengusul dan penyetuju. **Hasil:** hanya versi yang dilihat penyetuju dapat dijalankan.

Pengusul membuat proposal versi 1 dengan payload hash. Penyetuju menolak atau meminta revisi. Perubahan material membuat versi 2, hash baru, dan status pending baru. Approval versi 1 menjadi stale. Executor memeriksa hash/version/expiry kembali saat memulai aksi.

### WF-010 — Pemulihan eksekusi gagal

**Aktor:** operator dan sistem job. **Hasil:** job terminal dengan bukti, atau tertahan sebagai unknown sampai direkonsiliasi.

Executor claim job memakai lease dan idempotency key. Jika kegagalan pasti sebelum provider menerima aksi, retry terbatas diperbolehkan. Jika response tidak pasti, sistem memeriksa provider reference/status. Hanya setelah hasil aman diketahui boleh retry atau kompensasi. Audit menyimpan attempt dan keputusan.

### WF-011 — Loop outcome dan pembelajaran

**Aktor:** analis dan pemilik policy. **Hasil:** hipotesis ditinjau tanpa update policy otomatis.

Sebelum aksi, pengguna menetapkan baseline, target dan jendela. Setelah aksi, sistem mencatat hasil serta missingness. Evaluator deterministik membandingkan target. Analis menambahkan feedback, lalu sistem mengusulkan hipotesis. Evaluasi offline membandingkan versi. Policy baru hanya terbit setelah review/approval pemilik.

### WF-012 — Operasi tim terkendali

**Aktor:** pemilik, anggota, approver. **Hasil:** anggota hanya melakukan aksi yang diberikan.

Pemilik mengirim undangan sekali pakai dengan expiry dan role. Anggota menerima undangan dan session mendapatkan tenant membership aktif. Operator membuat permintaan. Service dan repository memeriksa izin per request. Approval memisahkan pembuat dari approver jika policy mengharuskan. Pencabutan membership berlaku pada request berikutnya dan workflow pending diperiksa ulang.

### WF-013 — Impor dan rekonsiliasi

**Aktor:** operator. **Hasil:** setiap baris tercatat sebagai diterapkan, ditolak, atau konflik.

Operator mengunggah file, memetakan kolom dan melihat preview. Parser membatasi ukuran/format. Validasi mendeteksi SKU duplikat, field wajib hilang, format angka, dan konflik versi. Operator memutuskan konflik; batch menerapkan idempoten per import ID. Ringkasan hitung input, diterima, ditolak dan konflik harus sama dengan hasil persistensi.

### WF-014 — Simulasi terisolasi

**Aktor:** pemilik/analis. **Hasil:** comparison dari baseline tanpa mutasi objek live.

Pengguna memilih snapshot frozen dan mengubah asumsi di scenario. Service menghitung nominal dengan formula versi tertentu. LLM hanya membantu menjelaskan. Hasil menyebut baseline, delta, window, dan input tidak diketahui. Menjadikan scenario sebagai proposal membuat objek baru yang harus melalui policy dan approval.

### WF-015 — Privasi dan siklus data

**Aktor:** pemilik data dan privacy operator. **Hasil:** request terverifikasi dengan cakupan, status, dan bukti.

Sistem memverifikasi actor, tenant, dan jenis permintaan. Pemilik menentukan data yang tercakup serta kebijakan retensi. Proses menonaktifkan pemrosesan baru, membersihkan turunan yang dapat dihapus, dan menandai salinan yang masih menunggu sesuai retensi. Audit menyimpan fakta proses tanpa menyimpan secret atau konten yang dihapus.

[Recovery per UF](ERROR-RECOVERY-FLOWS.md) · [alur per capability](USER-FLOW-REGISTRY.md)

[Daftar bagian](README.md)
