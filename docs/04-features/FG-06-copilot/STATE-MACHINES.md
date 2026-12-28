# FG-06 · STATE-MACHINES

SM-COP-001 · Siklus interaksi copilot

```mermaid
stateDiagram-v2
    [*] --> asked
    asked --> answered: valid
    asked --> asked: dokumen rujukan sudah dicabut
    answered --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
