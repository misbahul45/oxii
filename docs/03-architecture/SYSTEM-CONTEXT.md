# Konteks sistem

```mermaid
flowchart TB
  Owner[Owner dan anggota tenant] --> Web[Next.js web]
  Web --> API[FastAPI]
  API --> PG[(PostgreSQL)]
  API --> Redis[(Redis)]
  API --> LLM[Provider LLM melalui adapter]
  API --> Q[QStash untuk callback job produksi]
  Q -->|signed callback| API
  API --> External[Provider terotorisasi]
```

Web adalah klien untuk sesi dan alur pengguna. API menjalankan otorisasi, aturan domain, dan persistensi. PostgreSQL menyimpan data tahan lama. Redis membantu cache/koordinasi. Provider luar hanya dipanggil dari backend melalui adapter dengan scope dan izin yang terverifikasi.

Development memakai provider `local_test` dan LLM tiruan bila sesuai. Preview/production menolak `local_test`. QStash bukan proses worker yang hidup terus di Vercel. Batas proses dan provider nyata tercatat di [arsitektur container](CONTAINER-ARCHITECTURE.md) dan [arsitektur sistem](../ARCHITECTURE.md).

[Daftar bagian](README.md)
