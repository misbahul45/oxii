# FG-19 · STATE-MACHINES

SM-SIM-001 · Siklus interaksi sandbox

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> simulated: valid
    draft --> draft: biaya dasar tidak diketahui
    simulated --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
