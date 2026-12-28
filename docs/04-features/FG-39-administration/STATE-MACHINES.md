# FG-39 · STATE-MACHINES

SM-ADM-001 · Siklus interaksi administration

```mermaid
stateDiagram-v2
    [*] --> requested
    requested --> reviewed: valid
    requested --> requested: persetujuan pemilik tidak ada
    reviewed --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
