# Matriks bukti PM V3

Baseline 99a221a. Semua baris ber-PIC PM dengan status awal INTEGRATION_PENDING. V = VERIFIED, I = IMPLEMENTED_UNVERIFIED, P = PARTIAL, M = MISSING, X = EXTERNAL_DEPENDENCY, N = NOT_APPLICABLE. V hanya berlaku untuk cakupan lokal yang diuji. X memerlukan bukti D1 atau D3. N pada migrasi berarti memakai penyimpanan yang sudah ada. Lihat [bukti per tugas](../15-handoff/PM-SAAS-REPORT.md) dan [alokasi](../10-project-management/MASTER-TASK-ALLOCATION.md).

| Tugas | FG | Domain | Layanan | Persistensi | Migrasi PM | API | Validasi input | Skema respons | Otorisasi | Isolasi | Langganan | Event | Job | Rute web | Komponen | Interaksi | Klien API | Pemulihan | Unit | Integrasi lokal | Browser | Dokumen | Acceptance |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TASK-CTX-001 | FG-06 | P | P | P | N | P | P | P | P | P | X | P | P | N | N | N | N | P | V | P | N | V | P |
| TASK-SIG-001 | FG-20 | P | P | V | N | V | I | I | P | P | X | P | N | V | V | V | V | P | V | P | V | V | P |
| TASK-ACT-001 | FG-21 | P | P | V | N | V | I | I | P | P | X | P | N | V | V | V | V | P | V | P | V | V | P |
| TASK-KNO-001 | FG-26 | P | P | V | N | V | I | I | P | P | X | P | N | V | V | V | V | P | V | P | V | V | P |
| TASK-SIG-002 | FG-20 | P | P | V | N | V | I | I | P | P | X | P | N | V | V | V | V | P | V | P | V | V | P |
| TASK-EXE-001 | FG-23 | P | P | I | N | I | I | I | P | P | X | P | N | I | I | I | I | P | V | P | I | V | P |
| TASK-ACT-002 | FG-21 | P | P | V | N | V | I | I | P | P | X | P | N | V | V | V | V | P | V | P | V | V | P |
| TASK-COP-001 | FG-06 | P | P | V | N | V | I | I | P | P | X | P | N | V | V | V | V | P | V | P | V | V | P |
| TASK-KGR-001 | FG-27 | P | P | I | N | I | I | I | P | P | X | P | N | I | I | I | I | P | V | P | I | V | P |
| TASK-MEM-001 | FG-28 | P | P | V | N | V | I | I | P | P | X | P | N | V | V | V | V | P | V | P | V | V | P |
| TASK-KNO-002 | FG-26 | P | P | V | N | V | I | I | P | P | X | P | N | V | V | V | V | P | V | P | V | V | P |
| TASK-LRN-001 | FG-30 | P | P | I | N | I | I | I | P | P | X | P | N | I | I | I | I | P | V | P | I | V | P |
| TASK-EXE-002 | FG-23 | P | P | I | N | I | I | I | P | P | X | P | N | I | I | I | I | P | V | P | I | V | P |
| TASK-COP-002 | FG-06 | P | P | V | N | V | I | I | P | P | X | P | N | V | V | V | V | P | V | P | V | V | P |
| TASK-KGR-002 | FG-27 | P | P | V | N | V | I | I | P | P | X | P | N | V | V | V | V | P | V | P | V | V | P |
| TASK-PER-001 | FG-29 | P | P | V | N | V | I | I | P | P | X | P | N | V | V | V | V | P | V | P | V | V | P |
| TASK-MEM-002 | FG-28 | P | P | V | N | V | I | I | P | P | X | P | N | V | V | V | V | P | V | P | V | V | P |
| TASK-LRN-002 | FG-30 | P | P | I | N | I | I | I | P | P | X | P | N | I | I | I | I | P | V | P | I | V | P |
| TASK-EVL-001 | FG-06 | P | P | P | N | P | P | P | P | P | X | P | P | N | N | N | N | P | V | P | N | V | P |
| TASK-PER-002 | FG-29 | P | P | V | N | V | I | I | P | P | X | P | N | V | V | V | V | P | V | P | V | V | P |

Pemeriksaan V3 dilanjutkan pada `1e4183e` dengan perubahan lokal. Kolom Browser mencatat jalur yang benar-benar dijalankan. Untuk SIG-002 pengakuan dilakukan pada pengujian host dan konfirmasi ulang diuji dalam Docker. COP-002 membuktikan jawaban berbukti dan abstensi pada jalur lokal. Tidak ada verifikasi model eksternal. Kolom Unit mencatat cakupan aturan domain dalam suite, tanpa menyatakan seluruh kriteria terpenuhi. Lihat [batas per penyedia](../15-handoff/PM-SAAS-REPORT.md#handoff-penyedia).
