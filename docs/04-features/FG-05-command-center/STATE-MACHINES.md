# FG-05 · STATE-MACHINES

SM-CMD-001 · Siklus interaksi command-center

```mermaid
stateDiagram-v2
    [*] --> idle
    idle --> visible: valid
    idle --> idle: periode terbalik
    visible --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
