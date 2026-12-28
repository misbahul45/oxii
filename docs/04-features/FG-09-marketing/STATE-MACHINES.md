# FG-09 · STATE-MACHINES

SM-CAM-001 · Siklus interaksi marketing

```mermaid
stateDiagram-v2
    [*] --> proposed
    proposed --> draft: valid
    proposed --> proposed: biaya melebihi batas
    draft --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
