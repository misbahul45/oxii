# FG-23 · STATE-MACHINES

SM-EXE-001 · Siklus interaksi execution

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> completed: valid
    queued --> queued: persetujuan kedaluwarsa
    completed --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
