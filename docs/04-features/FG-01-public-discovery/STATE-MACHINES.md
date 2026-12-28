# FG-01 · STATE-MACHINES

SM-PUB-001 · Siklus interaksi public-discovery

```mermaid
stateDiagram-v2
    [*] --> public
    public --> published: valid
    public --> public: tautan tujuan tidak tersedia
    published --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
