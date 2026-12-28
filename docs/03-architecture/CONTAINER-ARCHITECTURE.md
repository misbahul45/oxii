# Arsitektur container

## Development lokal

```mermaid
flowchart LR
  Browser --> Web[Next.js web]
  Web --> API[FastAPI]
  API --> PG[(PostgreSQL)]
  API --> Redis[(Redis lokal)]
  API --> LLM[LLM mock]
  API --> Receiver[signed local_test receiver]
```

Compose menjalankan web dan API pada container terpisah, PostgreSQL dan Redis sebagai dependency. `JOB_DISPATCH_PROVIDER=local_test` memakai jalur signed receiver untuk development/test. `bun run dev` tidak menjalankan QStash host binary.

## Produksi

```mermaid
flowchart LR
  User --> WebFn[Vercel oxii-web]
  WebFn --> ApiFn[Vercel oxii-api]
  ApiFn --> Neon[(Neon PostgreSQL)]
  ApiFn --> Upstash[(Upstash Redis)]
  ApiFn --> QStash[Upstash QStash]
  QStash -->|signed callback| ApiFn
  ApiFn --> LLMProvider[LLM provider terkonfigurasi]
```

Vercel Function tidak menjadi worker permanen. QStash mengirim callback terverifikasi. Filesystem function bukan state durable. External provider dipakai hanya setelah credential, scope, dan timeout dikonfigurasi.

Port Compose diterbitkan ke loopback host. Jangan menyimpulkan containment untuk proses lain hanya dari dapat diaksesnya `127.0.0.1`. Server QStash lokal hanya boleh dijalankan dalam container terisolasi dengan port loopback-only dan bukti containment langsung.

[Daftar bagian](README.md)
