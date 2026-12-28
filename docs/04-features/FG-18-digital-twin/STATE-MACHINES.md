# FG-18 · STATE-MACHINES

SM-TWN-001 · Siklus interaksi digital-twin

```mermaid
stateDiagram-v2
    [*] --> collecting
    collecting --> frozen: valid
    collecting --> collecting: metrik berasal dari periode berbeda
    frozen --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
