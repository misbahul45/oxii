# Batas modul

| Modul | Boleh memiliki | Tidak boleh memiliki |
|---|---|---|
| `auth`, `accounts`, `foundation` | akun, sesi, tenant, membership, profil | status bisnis yang dimiliki feature lain |
| domain feature di `apps/api/oxii/modules` | router tipis, schema transport, service, repository, model milik modul | query tabel modul lain secara bebas |
| `orchestration`, `agents`, `memory` | state workflow, registry agent/tool, batas checkpoint | akses SQL atau efek tulis tak terotorisasi |
| `jobs`, `infrastructure/qstash` | lease, dispatch, signed receiver, deduplikasi | keputusan domain yang seharusnya ada pada service |
| `core` | konfigurasi, dependency injection, security primitives, error dasar | aturan bisnis feature |
| `apps/web/src/features` | UI dan query satu capability | secret server atau business logic di shared UI |
| `packages/api-client` | kode hasil generate | edit manual atau schema sumber |

Setiap feature mengikuti alur router → service → repository. Dependency antar modul bergerak melalui interface typed atau event yang telah didaftarkan. Hindari siklus import dan akses tabel silang.

[Daftar bagian](README.md)
