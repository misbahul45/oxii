# FG-11 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-INB-001 · Siklus interaksi inbox

```mermaid
stateDiagram-v2
    [*] --> unassigned
    unassigned --> linked: valid
    unassigned --> unassigned: nomor cocok dengan dua pelanggan
    linked --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
