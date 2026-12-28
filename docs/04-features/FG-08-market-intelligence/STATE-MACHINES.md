# FG-08 · STATE-MACHINES

SM-MKT-001 · Siklus interaksi market-intelligence

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> recorded: valid
    draft --> draft: sumber tidak diberikan
    recorded --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
