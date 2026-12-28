# Tata kelola proyek

## Wewenang dan akuntabilitas

Peran berikut adalah tanggung jawab, bukan klaim tentang nama orang yang telah ditunjuk.

| Peran | Tanggung jawab |
| --- | --- |
| Project Manager | Prioritas backlog, penetapan kapasitas dan sprint, penerimaan risiko residual, penunjukan owner peran, serta satu-satunya pihak yang boleh menggabungkan PR. |
| Product Owner | Outcome, batas produk, prioritas backlog, dan penerimaan kriteria pengguna. |
| Technical Lead | Desain lintas modul, kontrak, dan tinjauan risiko teknis. |
| Feature Owner | Satu cerita dan branch khusus; menjaga acceptance, perubahan implementasi, bukti, risiko dan dokumentasi terkait. |
| Database Engineer | Kepemilikan desain skema, migrasi Alembic, urutan upgrade/downgrade, dan bukti basis data. |
| QA | Kecocokan BDD, uji regresi, bukti hasil, dan pelaporan batas cakupan. |
| Security Reviewer | Tinjauan tenant, akses, secret, audit, serta risiko keamanan pada perubahan terkait. |
| DevOps Engineer | Pipeline dan local/preview runtime yang sudah ada, secret boundary, monitoring, callback, deployment readiness dan recovery plan. |

## Perubahan dan keputusan

Setiap cerita yang dapat dikirim mandiri mendapat tepat satu branch, direkam pada registry task/story, dan dibuka dari base yang disetujui setelah DoR lulus. Nama branch adalah metadata operasional, bukan dasar readiness fase atau sprint. Jangan membuat seluruh branch di muka. Kontrak publik, format data tersimpan, RLS, dan urutan migrasi memerlukan review teknis sebelum implementasi. Satu Database Engineer mengoordinasikan perubahan Alembic; migrasi paralel tidak boleh dibuat tanpa koordinasi tersebut. Keputusan arsitektur yang memengaruhi kontrak atau pilihan yang sulit dibalik dicatat sebagai ADR.

Setiap PR menyebut ID cerita, outcome, scope, dependensi, dampak kontrak/skema, hasil pemeriksaan Docker, risiko, rollback/pemulihan dan bukti. Reviewer menolak perubahan yang belum memenuhi DoD. Project Manager menggabungkan hanya setelah Product Owner menerima outcome, review teknis/security/QA yang relevan selesai, serta pemeriksaan wajib berhasil. Penulis tidak menggabungkan PR sendiri.

## Ritme keputusan dan eskalasi

Refinement menutup pertanyaan scope, field data, kontrak, titik test, effort relatif, dependency dan risiko sebelum item masuk sprint. Planning hanya menarik Ready items sampai batas kapasitas. Daily sync melaporkan hasil baru, blocker serta owner berikutnya, tanpa mengubah dependency state demi status board. Review menerima behavior dan evidence. Retrospective mencatat perubahan proses yang bisa diuji.

Perubahan scope selama sprint harus dicatat oleh PM beserta trade-off kapasitas dan dampaknya ke dependency. Perubahan kontrak atau migration membutuhkan review Technical Lead dan owner provider/consumer terkait. Temuan isolasi tenant atau izin menghentikan integrasi yang terdampak sampai ada evidence penutupan.

## Eskalasi

Catat blocker pada [register blocker](BLOCKERS.md) dengan dampak, pemilik peran, keputusan yang diperlukan, dan syarat untuk membuka kembali kerja. Konflik tenant/security segera dieskalasikan ke Security Reviewer dan Technical Lead. Konflik prioritas atau kapasitas dieskalasikan ke Project Manager. Jangan menyiasati dependency gate dengan mengubah status secara manual.
