# BLOCKERS

## Alokasi PM dan sistem AI pada 29 Desember 2026

Pada `master` di `0bcec8d`, status resmi cerita di bawah masih `NOT_STARTED`. [Bukti revisi 3](../11-engineering-loop/context/CURRENT-EXECUTION-STATE.md) menunjukkan bahwa tujuh tugas pendukung sudah membuka pengujian HTTP untuk 14 cerita pada salinan lokal. Tabel berikut memuat kriteria yang masih perlu disahkan oleh penyedia dan Technical Lead sebelum integrasi resmi. PM masih perlu meninjau kesiapan, kapasitas serta pemulihan.

| Cerita yang tertahan | Penyedia dan bukti yang membuka pemeriksaan ulang |
|---|---|
| TASK-COP-001, TASK-COP-002 | Tim C, FG-26. Publikasikan revisi panduan retur, buktikan kutipan dapat dibuka oleh tenant yang berhak dan versi yang dicabut tidak dikembalikan. Lihat [contoh uji](../04-features/FG-06-copilot/TEST-PLAN.md). |
| TASK-KGR-001, TASK-KGR-002 | Tim C, FG-26. Tunjukkan identitas versi dan digest yang stabil serta pemeriksaan akses sumber. Tim B menyediakan contoh produk aktif, ambigu dan diarsipkan untuk pengujian. |
| TASK-MEM-001, TASK-MEM-002 | Tim C, FG-26. Buktikan sumber preferensi dapat diperiksa dan pencabutan terdeteksi saat konteks dibaca ulang. |
| TASK-SIG-001, TASK-SIG-002 | Tim B, FG-17. Sediakan omzet harian terversi, periode dan satuan yang sebanding, termasuk kasus periode pembanding kosong. |
| TASK-ACT-001, TASK-ACT-002 | Tim A, FG-04. Buktikan pemilihan workspace menurut slug, peran manajer dan penolakan membership tidak aktif atau lintas tenant. |
| TASK-EXE-001, TASK-EXE-002 | Tim A, FG-22. Tunjukkan keputusan yang mengikat aktor, tenant, versi usulan dan kebijakan, beserta waktu kedaluwarsa. FG-22 menunggu FG-21 dan FG-34. |
| TASK-LRN-001, TASK-LRN-002 | Tim B, FG-24. Tunjukkan evaluasi selesai yang terhubung ke usulan, metrik, waktu observasi dan versi sumber setelah FG-23. |

Untuk MVP, dahulukan penerimaan identitas FG-02, lalu pemilihan workspace FG-04 dan publikasi FG-26. Sebelum integrasi TASK-COP-001, sepakati cara membaca ulang versi dan izin saat jawaban dikirim. [Kontrak FG-26](../04-features/FG-26-knowledge/CONTRACTS.md) baru mengusulkan publikasi dan pengarsipan. Belum ada bukti antarmuka baca yang memenuhi kebutuhan tersebut. Tidak perlu menunggu semua endpoint FG-26.

## Risiko fondasi

Drift OpenAPI `GET /ready` dan kegagalan doctor/infra:up dari container API adalah hasil pemeriksaan terdahulu. Verifikasi kontrak, doctor/infra:up, `bun run check`, `bun run check:ci`, dan E2E lulus setelah stack Docker dibangun ulang. Risiko RLS runtime tetap terbuka karena role produksi dan tenant context belum diverifikasi. Lihat [laporan verifikasi](../15-handoff/VERIFICATION-REPORT.md). Jangan ubah status registry untuk menyamarkan blocker.

[Daftar bagian](README.md)
