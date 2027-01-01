# SESSION-HANDOFF

Gunakan template [handoff sesi](../templates/SESSION-HANDOFF.md). Catat konteks versi, assignment, branch, files, keputusan, command hasil, revision DB, risiko, pekerjaan terbuka dan langkah berikutnya.

Jangan simpan kredensial, token, URL berparameter sensitif, payload pengguna, atau log mentah. Simpan hanya bukti minimum yang bisa diverifikasi. Tandai blocker yang butuh owner atau perubahan environment.

[Daftar bagian](README.md)

## Kelanjutan V3

Baseline awal `99a221a`. Reflog menunjukkan perpindahan eksternal dari `feat/fg06-task-ctx-001-ai-context` ke `master` dan fast-forward ke `1e4183e`. Periksa `git status` sebelum memisahkan perubahan lanjutan. Agen tidak membuat commit, merge atau push.

[Alokasi](../10-project-management/MASTER-TASK-ALLOCATION.md) dan [matriks 20 tugas PM](PM-EVIDENCE-V3.md) mengikuti ADR-008. Validator menerima 39 fitur, 2.603 rekaman dan 96 tugas aktif. FG-22 mengikat keputusan langsung ke USER. FG-33 menjadi arsip. Database pengembangan masih memakai skema lama, lihat [rencana migrasi](../06-database/TWO-ROLE-MIGRATION-SPEC.md).

## Penerimaan V5

[Bukti PM V5](PM-EVIDENCE-V5.md) mencatat 20 tugas PM terverifikasi. Uji provider Flaz berjalan melalui API lokal. Gunakan `/api/health` dan `/api/ready` untuk memeriksa deployment. Preview membutuhkan kredensial dan data terpisah.
