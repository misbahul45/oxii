# Knowledge dan retrieval

Ingestion berjalan sebagai draft: terima file, validasi ukuran dan MIME dari isi sebenarnya, ekstrak teks di sandbox, simpan provenance, tampilkan preview, lalu tunggu konfirmasi penerbit. Parser tidak boleh mempercayai instruksi yang tertanam di dokumen.

Retrieval menerapkan filter tenant dan izin sebelum pencarian semantik/teks. Candidate menyertakan document ID, version ID, lokasi kutipan, checksum, status publish, dan waktu. Reranker hanya boleh mengurutkan candidate yang sudah lolos filter akses.

Jawaban yang menyebut aturan usaha merujuk versi yang aktif saat query. Bila sumber dicabut atau ada konflik yang belum diselesaikan, AI menyatakan batasnya dan berhenti. Jangan mengirim dokumen privat ke model/provider sebelum consent, tujuan pemrosesan, dan konfigurasi provider cocok.

[Daftar bagian](README.md)
