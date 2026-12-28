# FG-16 · STATE-MACHINES

SM-FIN-001 · Siklus interaksi finance

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> posted: valid
    draft --> draft: referensi transaksi telah dibukukan
    posted --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
