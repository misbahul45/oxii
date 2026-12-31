# FG-06 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-COP-001 · Siklus interaksi copilot

```mermaid
stateDiagram-v2
    [*] --> asked
    asked --> answered: valid
    asked --> asked: dokumen rujukan sudah dicabut
    answered --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.

- SM-CTX-001 · requested → verified jika Tolak ADMIN, akun nonaktif, bisnis asing, hak AI kosong dan kuota habis sebelum memanggil model. Jika gagal, tolak tanpa efek.

- SM-EVL-001 · requested → verified jika Uji isolasi dua akun, batas iterasi, abstensi tanpa sumber dan pencegahan eksekusi mandiri. Jika gagal, tolak tanpa efek.
