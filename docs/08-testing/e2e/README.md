# Rencana browser E2E

[Regresi dan E2E dua peran](../TWO-ROLE-REGRESSION-AND-E2E.md) adalah acuan kanonik untuk skenario target, fixture, dan bukti.

Gunakan browser/container baru, akun sintetis, payment sandbox, dan stack Docker. Setiap skenario memeriksa actor, precondition, navigasi, UI state, efek API/database/event/audit, jalur gagal, recovery, dan cleanup.

| ID | Alur | Pemeriksaan khusus |
|---|---|---|
| E2E-TWO-ROLE-001 | Registrasi hingga operasi dan AI | Satu USER, satu bisnis, tidak ada workspace atau role picker, hasil tindakan dan usage konsisten |
| E2E-TWO-ROLE-002 | ADMIN platform | User, plan, subscription, usage, support, suspension, restore, dan audit tanpa data privat |
| E2E-TWO-ROLE-003 | Subscription lifecycle | Sandbox payment, quota, upgrade, dan callback duplikat tanpa efek ganda |
| E2E-TWO-ROLE-004 | Isolasi dua USER | UI, API, AI, job, subscription, dan storage tidak bocor lintas bisnis |
| E2E-TWO-ROLE-005 | Migrasi legacy | Data valid utuh, staff tidak dipromosikan, konflik dilaporkan, session lama tidak memulihkan akses |
| E2E-TWO-ROLE-006 | Routing dan navigasi | USER menuju bisnis sendiri dan ADMIN menuju `/admin` tanpa UI tim atau workspace |
| E2E-TWO-ROLE-007 | UI state dan aksesibilitas | Loading, empty, error, success, validation, disabled, retry, mobile, desktop, dan keyboard |
| E2E-TWO-ROLE-008 | Recovery | Session, timeout, expiry, quota, dan subscription recovery tanpa retry buta |

Semua skenario di atas adalah rencana. E2E aktual 2/2 pada baseline lama tidak mewakili cakupan target. Jangan menandai skenario lulus sebelum automation dan inspeksi browser benar-benar berjalan.

[Matriks cakupan](../TEST-COVERAGE-MATRIX.md)

[Pengujian](../README.md)
