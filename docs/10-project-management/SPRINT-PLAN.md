# Rencana sprint

## Status

Sprint pertama masih **usulan, belum disetujui, dan belum dimulai**. Kapasitas sementara dibatasi 10 poin. Kandidatnya adalah US-PUB-001 (5 poin) dan US-AUT-001 (5 poin), masing-masing memakai task/branch yang tertera di [peta backlog](STORY-TASK-PLAN.md). Ini usulan satu sprint, bukan komitmen atau penugasan. Validasi akhir harus membaca kembali story, acceptance, status dan dependency canonical.

## Kapasitas

Kapasitas sementara adalah batas **10 story points untuk dua minggu**, bukan velocity terukur. Ambil paling banyak item yang memenuhi DoR dan total estimasi tidak melebihi batas setelah memperhitungkan waktu review, QA, on-call, dan cuti. Belum ada data throughput sprint yang dapat mendukung komitmen lebih tinggi.

## Backlog usulan S01

| Story / task | Tujuan | Poin | Owner role | Dependency/readiness | Branch target | Exit evidence |
|---|---|---:|---|---|---|---|
| US-PUB-001 / TASK-PUB-001 | Membuka ringkasan produk dan tautan pendaftaran tanpa sesi | 5 | Frontend Engineer | Tidak punya feature dependency; DoR, acceptance, jalur gagal dan target UI harus disepakati | `feat/fg01-task-pub-001-public-discovery` (rencana saja) | E2E publik, test kontrak/resource, akses keyboard dan bukti jalur tujuan tersedia |
| US-AUT-001 / TASK-AUT-001 | Mendaftarkan pemilik dengan email/sandi dan menempatkan akun pada status menunggu verifikasi | 5 | Backend Engineer | Tidak punya feature dependency; definisi credential handling, email uniqueness, rate limit dan session outcome harus dikunci pada refinement | `feat/fg02-task-aut-001-authentication` (rencana saja) | Unit/integration/E2E untuk sukses, duplikasi email, retry dan penolakan; data secret tidak tercatat |

## Tujuan, dependensi, dan alur kerja

Tujuan sprint adalah membuktikan jalur publik menuju pendaftaran dan mencatat akun baru dengan status verifikasi yang benar. Ini hanya kandidat pekerjaan. Story tetap belum Ready sampai DoR lulus dan blocker foundation/kontrak tercatat ditutup atau secara eksplisit tidak memengaruhi scope.

| Workstream | Parallel work | Checkpoint integrasi |
|---|---|---|
| Public discovery | Frontend Engineer menguji halaman publik dan tautan tujuan. | Route tampil tanpa sesi, keyboard dapat mengakses tautan, tujuan tidak menghasilkan halaman mati. |
| Authentication | Backend Engineer menyepakati request/error/session contract dan registrasi lewat auth yang ada. | Akun baru berstatus menunggu verifikasi; duplicate email dan retry tidak membuat efek ganda. |
| Quality | QA menyiapkan fixture aman, penolakan input dan evidence checklist. | Jalur UI/BFF ke API dan error envelope dibuktikan pada stack Docker. |

PM meninjau acceptance dan bukti di review; Technical Lead meninjau kontrak/auth; QA memeriksa jalur negatif; pemilik security ditambahkan bila perubahan memengaruhi sesi atau rate limit. Merge tetap wewenang PM.

## Kondisi mulai

PM menerima foundation dan menetapkan sprint; Product Owner menerima outcome; setiap story lulus DoR; Feature Owner ditunjuk; branch target dicek agar tidak menimpa pekerjaan lain. `GET /ready` drift tetap blocker kualitas untuk `bun run check` dan harus diselesaikan lewat scope kontrak/API yang berwenang sebelum DoD dapat diklaim. Kegagalan login 404 yang tercatat sebelumnya telah diikuti E2E pass setelah restart; perlakukan sebagai riwayat, bukan blocker aktif tanpa reproduksi baru.

## Checkpoint dan carry-over

- Planning: konfirmasi kapasitas, story points, pemilik, scope release, dependency, branch target dan test yang akan benar-benar dijalankan.
- Tengah sprint: cek status dependency/contract, integrasi serta review bottleneck. Replan bila blocker memperkirakan DoD tidak tercapai.
- Review: demo hasil yang berjalan, lihat acceptance/error path, dan catat command serta output verifikasi.
- Exit criteria: dua acceptance story terbukti, checks wajib sukses atau blocker memiliki keputusan PM yang terdokumentasi, docs/contract tersinkron, dan tidak ada risiko security/recovery yang disembunyikan.
- Carry-over: item belum memenuhi DoD kembali ke backlog dengan pekerjaan tersisa, penyebab, owner, dan estimasi ulang; jangan tandai selesai atau otomatis bawa sprint tanpa refinement.
- Retrospective: pilih satu tindakan proses, tetapkan owner role dan cara mengukur apakah perubahan membantu pada sprint berikutnya.

## Exit sprint

Sprint ditutup setelah review demo, setiap cerita memiliki bukti DoD atau dikembalikan ke backlog, risiko dan sisa kerja diperbarui, serta retro mencatat tindak lanjut dengan pemilik peran. Cerita yang tidak selesai tidak boleh dipindahkan ke DONE demi memenuhi target kapasitas. Hanya PM yang menyetujui risiko residual dan perubahan komitmen.

[Daftar bagian](README.md)
