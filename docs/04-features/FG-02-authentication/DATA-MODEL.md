# FG-02 · DATA-MODEL

Login memakai `users` serta tabel `audit_logs` yang sudah ada pada baseline. Backend menerbitkan token sesi bertanda tangan; sesi aktif tidak ditulis ke tabel `sessions`. Tabel `sessions` berstatus `DESIGN_ONLY` dan hanya relevan bila sesi persisten atau pencabutan token sisi server kelak disepakati. Periksa [cakupan tabel](../../06-database/TABLE-COVERAGE.md), [kamus data](../../06-database/DATA-DICTIONARY.md), dan registri [database-tables](../../registry/database-tables.json) sebelum merancang migrasi.
