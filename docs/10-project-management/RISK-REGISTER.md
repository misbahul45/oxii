# RISK-REGISTER

Risiko aktif meliputi bukti runtime role terbatas untuk tabel baru. Uji RLS lokal memakai role non-owner tetapi runtime lokal terukur sebagai superuser/BYPASSRLS, sehingga belum membuktikan isolasi deployment. Drift OpenAPI `/ready` dan kegagalan login yang tercatat sebelumnya sudah ditindaklanjuti; hasil E2E awal yang gagal bersifat historis. Lihat [laporan verifikasi](../15-handoff/VERIFICATION-REPORT.md). Jangan klaim kesiapan rilis sebelum hasil akhir quality gate tercatat.

[Daftar bagian](README.md)
