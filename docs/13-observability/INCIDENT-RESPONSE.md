# Respons insiden

1. Klasifikasikan dampak: confidentiality, integrity, availability, atau data correctness.
2. Hubungkan laporan dengan request/correlation/job ID tanpa meminta token atau payload sensitif.
3. Batasi aksi yang terdampak. Untuk dugaan aksi duplikat, pause retry dan periksa ledger/provider state.
4. Simpan evidence yang perlu dengan akses terbatas dan redaksi.
5. Pulihkan service atau policy sesuai runbook, lalu validasi tenant, saldo, approval, dan job state.
6. Catat timeline, scope, akar sebab, keputusan, pemilik, dan perbaikan yang dapat diverifikasi.
7. Tambahkan regression test, metrik, atau kontrol struktural bila akar sebab berulang.

Jangan menghapus log/audit terkait. Status security incident tidak berarti semua tenant terdampak; buktikan cakupannya dari evidence.

[Daftar bagian](README.md)
