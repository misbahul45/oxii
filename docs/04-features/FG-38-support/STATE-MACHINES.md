# FG-38 · STATE-MACHINES

SM-SUP-001 · Siklus interaksi support

```mermaid
stateDiagram-v2
    [*] --> new
    new --> open: valid
    new --> new: lampiran mengandung rahasia
    open --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
