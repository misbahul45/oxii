# FG-32 · STATE-MACHINES

SM-SYN-001 · Siklus interaksi import-sync

```mermaid
stateDiagram-v2
    [*] --> uploaded
    uploaded --> validated: valid
    uploaded --> uploaded: kolom SKU hilang
    validated --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
