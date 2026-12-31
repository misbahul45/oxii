# FG-17 · Dependensi

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## Hard gate

Tidak ada dependensi feature utuh.

Fitur memakai kontrak terbatas, bukan seluruh modul: FG-10 menyediakan fulfilled-order ledger berisi order ID, tenant, waktu terpenuhi, mata uang, total, dan version; FG-16 menyediakan posted-finance ledger berisi entry ID, tenant, waktu, mata uang, amount, dan version. Kontrak dan bukti sumber harus tersedia sebelum metrik dinyatakan lengkap.

TASK `TASK-ANA-001` memakai branch rencana `feat/fg17-task-ana-001-analytics` yang belum dibuat. Bukti kosong berarti belum ada verifikasi runtime.
