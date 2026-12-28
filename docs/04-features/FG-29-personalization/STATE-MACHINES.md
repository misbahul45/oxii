# FG-29 · STATE-MACHINES

SM-PER-001 · Siklus interaksi personalization

```mermaid
stateDiagram-v2
    [*] --> default
    default --> customized: valid
    default --> default: kartu tidak diizinkan
    customized --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
