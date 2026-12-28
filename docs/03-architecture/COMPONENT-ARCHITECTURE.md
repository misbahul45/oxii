# Komponen aplikasi

```mermaid
flowchart LR
  Browser --> NextApp[Next.js App Router]
  NextApp --> BFF[server-only BFF client]
  BFF --> Router[FastAPI router]
  Router --> Service[domain service]
  Service --> Repository[repository]
  Repository --> PostgreSQL
  Service --> Orchestrator[orchestration boundary]
  Orchestrator --> ModelAdapter[LLM adapter]
  Orchestrator --> ToolRegistry[allow-listed tools]
  Service --> Dispatcher[dispatch adapter]
```

Route menangani transport dan validasi HTTP. Service menerapkan aturan domain. Repository membatasi query menurut tenant. Orchestrator hanya mengembalikan hasil terstruktur atau proposal. Dispatcher tidak memutuskan otorisasi; service memvalidasi ulang tepat sebelum mutasi.

Di web, `src/components/ui` berisi komponen presentasi generik. Modul feature mengatur schema form, query, dan interaksi feature. Route handler server-only menjaga rahasia dan meneruskan sesi. Klien API terhasilkan dari OpenAPI.

[Daftar bagian](README.md)
