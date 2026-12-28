# FG-17 · STATE-MACHINES

SM-ANA-001 · Siklus interaksi analytics

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> computed: valid
    pending --> pending: zona waktu usaha belum ditetapkan
    computed --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
