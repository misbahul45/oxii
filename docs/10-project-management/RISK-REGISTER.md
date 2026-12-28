# RISK-REGISTER

Risiko terbuka yang perlu ditangani sebelum rilis meliputi drift OpenAPI `/ready`, login yang pernah 404 sebelum restart web, dan bukti runtime role terbatas untuk tabel baru. Uji RLS lokal memakai role non-owner tetapi runtime lokal terukur sebagai superuser/BYPASSRLS, sehingga belum membuktikan isolasi deployment. Log E2E pernah menampilkan credential demo pada URL; nilai itu tidak disalin ke dokumen. Pemilik peran Web, API, dan Database menutup risiko sesuai [laporan verifikasi](../15-handoff/VERIFICATION-REPORT.md) sebelum kesiapan rilis diklaim.

[Daftar bagian](README.md)
