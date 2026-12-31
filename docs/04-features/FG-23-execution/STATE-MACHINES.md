# FG-23 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-EXE-001 · Siklus interaksi execution

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> completed: valid
    queued --> queued: persetujuan kedaluwarsa
    completed --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
