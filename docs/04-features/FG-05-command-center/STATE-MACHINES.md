# FG-05 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-CMD-001 · Siklus interaksi command-center

```mermaid
stateDiagram-v2
    [*] --> idle
    idle --> visible: valid
    idle --> idle: periode terbalik
    visible --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
