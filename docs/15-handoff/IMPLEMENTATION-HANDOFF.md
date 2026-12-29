# IMPLEMENTATION-HANDOFF

## Status

[Revisi 3](../11-engineering-loop/context/CURRENT-EXECUTION-STATE.md) memuat inventaris asal 21 worktree, urutan migrasi dan hasil uji lokal. Direktori kerja `master` lokal menjalankan 14 alur PM melalui HTTP. Halaman Copilot pengembangan menambahkan formulir sumber aktif melalui `/bff/copilot`. Kontrak ini belum disetujui untuk produksi. Bagian berikut menjelaskan basis sebelum perubahan.

Pada `0bcec8d`, halaman `/copilot` merender `CopilotPage`. Fungsi `handleSubmit` di komponen itu memanggil `bffRequest` langsung untuk mengirim `POST /bff/jobs` dan menyimpan `job_id`. Alur ini belum membuktikan jawaban bersumber. Tim C menangani publikasi serta tampilan. PM menangani pencarian dan jawaban. Tinjau [contoh uji lintas tenant](../04-features/FG-06-copilot/TEST-PLAN.md) bersama sebelum menetapkan format kutipan, penolakan, sumber kosong dan retry.

## Urutan tinjauan lokal

Mulai dari WSP-001 setelah FG-02 diterima. Tinjau KNO-001 dan KNO-002 bersama tim C sebelum COP, KGR dan MEM. Tinjau ANA-001 dengan tim B sebelum SIG. Untuk ACT, periksa peran workspace terlebih dahulu. Tinjau EXE sesudah FG-21, FG-34 dan FG-22, lalu LRN sesudah FG-24. Dalam setiap pasangan, tinjau 001 sebelum 002. Jalankan kembali pemeriksaan gabungan dan uji alur tiap penyedia sebelum penggabungan oleh PM. Gunakan direktori utama `oxii` untuk seluruh perubahan lokal.

## Sebelum implementasi fitur

1. Buka task di registry dan pastikan Definition of Ready.
2. Pakai branch dedicated dari registry. Jangan bekerja pada branch `master` bersama.
3. Baca acceptance criteria, BDD, API/data contract, dependencies, ADR dan scoped `AGENTS.md`.
4. Tulis tes untuk aturan deterministik sebelum logic.
5. Jalankan checks dalam Docker dan lampirkan command serta hasil.
6. Sinkronkan registry dan docs. Project Manager saja yang merge.

Verifikasi OpenAPI `GET /ready`, quality gate, dan E2E lulus pada stack Docker yang dibangun ulang. Project Manager dapat meninjau foundation dan bukti.

[Daftar bagian](README.md)
