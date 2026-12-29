# BLOCKERS

## Dependensi tugas PM dan sistem AI

Bukti lokal mencakup pengujian HTTP 14 tugas AI. Gunakan [papan proyek](PROJECT-BOARD.md) untuk status baseline dan [alokasi tugas](MASTER-TASK-ALLOCATION.md) untuk PIC penyedia. Penyedia dan Technical Lead meninjau bukti yang diperlukan sebelum integrasi.

| Cerita yang tertahan | Penyedia dan bukti yang membuka pemeriksaan ulang |
|---|---|
| TASK-KNO-001, TASK-KNO-002 | D3 menyediakan FG-04. Buktikan sesi aktif dan batas tenant, termasuk setelah pergantian workspace. |
| TASK-COP-001, TASK-COP-002 | PM menyediakan FG-26. Buktikan kutipan revisi retur dapat dibuka oleh tenant yang berhak dan versi yang dicabut tidak dikembalikan. Lihat [rencana uji](../04-features/FG-06-copilot/TEST-PLAN.md). |
| TASK-KGR-001, TASK-KGR-002 | PM menyediakan FG-26. Tunjukkan identitas versi, digest stabil, dan pemeriksaan akses sumber. D2 menyediakan fixture produk aktif, ambigu, dan diarsipkan. |
| TASK-MEM-001, TASK-MEM-002 | PM menyediakan FG-26. Buktikan sumber preferensi dapat diperiksa dan pencabutan terdeteksi saat konteks dibaca ulang. |
| TASK-SIG-001, TASK-SIG-002 | D2 menyediakan FG-17. Buktikan omzet harian terversi, periode dan satuan yang sebanding, serta kasus periode pembanding kosong. |
| TASK-ACT-001, TASK-ACT-002 | D3 menyediakan FG-04. Buktikan pemilihan berdasarkan slug, otorisasi manajer, dan penolakan keanggotaan yang dicabut atau lintas tenant. |
| TASK-EXE-001, TASK-EXE-002 | D1 menyediakan FG-22. Buktikan persetujuan mengikat aktor, tenant, versi usulan, kebijakan, dan waktu kedaluwarsa. FG-22 memerlukan FG-21 dari PM dan FG-34 dari D1. |
| TASK-LRN-001, TASK-LRN-002 | D1 menyediakan FG-24. Buktikan evaluasi terhubung ke eksekusi FG-23, metrik FG-17, waktu observasi, dan versi sumber. |
| TASK-PER-001, TASK-PER-002 | PM menyediakan FG-28. Buktikan konteks preferensi terkonfirmasi dapat dibaca dan preferensi yang dicabut berhenti memengaruhi personalisasi. |

Dahulukan penerimaan FG-02, FG-04, lalu FG-26 untuk membuka rantai knowledge dan Copilot. Tinjau kembali endpoint baca versi dan pengecekan izin dari implementasi lokal terhadap [kontrak FG-26](../04-features/FG-26-knowledge/CONTRACTS.md) sebelum menyambungkan runtime konsumen.

## Risiko fondasi

Drift OpenAPI `GET /ready` dan kegagalan doctor/infra:up dari container API adalah hasil pemeriksaan terdahulu. Verifikasi kontrak, doctor/infra:up, `bun run check`, `bun run check:ci`, dan E2E lulus setelah stack Docker dibangun ulang. Risiko RLS runtime tetap terbuka karena role produksi dan tenant context belum diverifikasi. Lihat [laporan verifikasi](../15-handoff/VERIFICATION-REPORT.md). Jangan ubah status registry untuk menyamarkan blocker.

[Daftar bagian](README.md)
