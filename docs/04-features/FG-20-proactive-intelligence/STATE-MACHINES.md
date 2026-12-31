# FG-20 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-SIG-001 · Siklus interaksi proactive-intelligence

```mermaid
stateDiagram-v2
    [*] --> detected
    detected --> reviewed: valid
    detected --> detected: periode pembanding kosong
    reviewed --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
