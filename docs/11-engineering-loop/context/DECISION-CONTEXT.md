# Konteks keputusan

- Gunakan `tenants` untuk isolasi usaha. Jangan membuat entitas workspace kedua tanpa keputusan domain baru.
- Model operasional per fitur tetap modular di API. Route memanggil service, service menggunakan repository. Database constraint menegakkan integritas yang tidak bergantung pada HTTP.
- PostgreSQL menyimpan fakta. Redis hanya cache/koordinasi.
- Setiap perubahan schema memakai Alembic. Revisi yang diterapkan tidak diedit.
- RLS foundation memakai tenant context lokal transaksi. Runtime lama tidak disentuh sampai konteks dan role diuji.
- `financial_transactions`, `jobs` dan checkpoint masing-masing menjadi sumber untuk ledger transaksi, job delivery, dan state graph yang telah ada.
- Tidak ada deployment atau perubahan prod dalam sesi ini.

Gunakan ADR di `docs/14-decisions/` sebagai sumber keputusan rinci. Catat keputusan baru di sana sebelum menyebarkannya ke handoff.
