# FG-24 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-OUT-001 · Siklus interaksi outcome

```mermaid
stateDiagram-v2
    [*] --> waiting
    waiting --> evaluated: valid
    waiting --> waiting: jendela pengukuran belum selesai
    evaluated --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
