# RACI-MATRIX

Legenda: R = mengerjakan, A = akuntabel, C = dikonsultasikan, I = diberi tahu. Setiap cerita tetap memiliki satu Feature Owner yang ditunjuk dari peran pada registry.

| Aktivitas | PM | PO | Tech Lead | Feature Owner | DB Engineer | QA | Security | DevOps |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Prioritas, sprint dan kapasitas | A | R | C | C | I | C | I | I |
| Acceptance dan outcome | C | A/R | C | R | C | C | C | I |
| Feature implementation | I | C | C | A/R | C | C | C | C |
| Kontrak lintas domain | I | C | A | R | C | C | C | C |
| Schema/migration | I | I | A | C | R | C | C | I |
| Test plan dan bukti behavior | I | C | C | R | C | A/R | C | C |
| Security/tenant review | I | I | C | R | C | C | A/R | C |
| Runtime/recovery readiness | I | I | C | R | C | C | C | A/R |
| Risiko residual | A | C | R | C | C | C | C | C |
| Merge PR | A/R | I | C | I | I | I | I | I |

Jika seseorang menjalankan lebih dari satu peran, PM mencatat reviewer independen untuk keputusan berisiko. Saat kontrak berubah, Feature Owner memberitahu seluruh consumer pada registry sebelum runtime wiring.

[Daftar bagian](README.md)
