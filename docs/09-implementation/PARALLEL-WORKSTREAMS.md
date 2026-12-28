# PARALLEL-WORKSTREAMS

## Workstream paralel

| Workstream | Parallel work | Integrasi menunggu |
|---|---|---|
| Identity | FG-01 public discovery dan FG-02 account dapat dispesifikasi terpisah. | Fondasi dan kontrak routing/auth diterima. FG-04 menunggu auth hard. |
| Operasi dasar | FG-12 customers, FG-13 catalog, dan FG-16 finance dapat dibangun setelah FG-04. Procurement juga dapat berjalan dengan contract sendiri. | FG-10 butuh customer dan catalog hard serta stock reservation receipt contract. |
| Analitik | Definisi metric, event/data contract dan test fixture dapat disiapkan ketika sales/finance dibangun. | FG-17 menunggu order dan finance ledger contracts. FG-18 hard menunggu analytics. |
| Pengetahuan | FG-25 multimodal dan FG-26 knowledge dapat berjalan terpisah setelah workspace. | FG-27 dan FG-28 menunggu knowledge hard. Copilot menunggu knowledge. |
| Agentic | Policy spec, proposal spec, dan evidence format dapat dirancang berdampingan. | FG-22 menunggu FG-21 dan FG-34. Execution menunggu approval. Outcome menunggu execution hard dan metric snapshot contract. |
| Konektivitas | Import contracts dan notification contract dapat didesain berdampingan. | Integrations menunggu consent/security; import menunggu catalog. |

Dokumentasi, schema planning dan test doubles dapat berjalan setelah interface dibekukan. Runtime wiring menunggu provider readiness sesuai registry.

Alembic memakai satu head. Satu migration owner membuat revision bersama secara berurutan; parallel workers tidak membuat migration head independen atau menerapkan migration bersamaan.

[Daftar bagian](README.md)
