# Piramida pengujian

| Lapisan | Yang dibuktikan | Alat dan batas |
|---|---|---|
| Unit | aturan deterministik, rumus, parser, transition, policy | pytest atau Vitest; tanpa jaringan dan tanpa database kecuali test menguji adapter |
| Database | constraint, FK composite, transaction isolation, RLS, rollback, uniqueness | PostgreSQL lokal dalam schema sementara; jangan mengganti dengan mock |
| Integration | batas service dan penyimpanan/cache/queue/provider adapter | PostgreSQL dan Redis lokal; provider AI, payment, dan eksternal ditiru secara deterministik kecuali kontrak provider memang sedang diuji |
| Contract | schema request/response/event kompatibel dengan consumers | OpenAPI generate/verify dan consumer contract assertions |
| E2E | navigasi, sesi, state UI, hasil yang bertahan | Playwright di stack Docker; fixture `ADMIN`, dua `USER`, dan bisnis sintetis terpisah |
| Load | perilaku pada laju request yang terkendali | k6 pada lingkungan terisolasi; bukan pada production |
| AI eval | grounding, abstain, tool choice, policy dan kualitas bahasa | corpus berlabel, model dan prompt berversi, reviewer untuk risiko tinggi |

Jaga test bawah lebih cepat dan lebih banyak. Tambah E2E hanya untuk alur lintas komponen yang tidak dapat dibuktikan di bawah. Jalankan seluruh check sesuai [engineering instructions](../../AGENTS.md).

[Daftar bagian](README.md)
