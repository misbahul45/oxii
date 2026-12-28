# Arsitektur AI

OXII menggabungkan fungsi deterministik, service domain, query, node workflow, komponen LLM, dan beberapa agent terbatas. LLM tidak memegang otoritas atas tenant, policy, nominal transaksi, persetujuan, atau efek eksternal.

## Jalur kontrol

```mermaid
flowchart LR
  Req[request typed] --> Auth[auth dan tenant]
  Auth --> Intent[intent dan risk]
  Intent --> Context[retrieve izin dan evidence]
  Context --> Plan[analisis / rencana terstruktur]
  Plan --> Validate[schema, provenance, policy]
  Validate -->|jawaban baca| Return[response + citations]
  Validate -->|aksi| Proposal[proposal versi dan hash]
  Proposal --> Approval[human approval]
  Approval --> Execute[service domain + idempotency]
  Execute --> Outcome[verify dan ukur hasil]
```

## Peta tanggung jawab

| ID | Tanggung jawab | Bentuk | Input → output | Konteks dan tools | Diizinkan; dilarang | Risiko dan approval | Budget, timeout, retry, fallback | Evaluasi dan observability |
|---|---|---|---|---|---|---|---|---|
| AI-RSP-01 | Supervisor | workflow node | request → route/status | state typed, registry | pilih alur; tidak memilih izin baru | sedang; handoff jika aksi | budget per run; timeout total; retry hanya node aman; fallback to reject | transition coverage, run ID/status |
| AI-RSP-02 | Intent interpretation | LLM-assisted + parser deterministik | teks → intent terstruktur | request dan role | klasifikasi maksud; dilarang mengubah actor/tenant | rendah; review jika confidence di bawah batas | satu call; timeout singkat; retry terbatas; fallback `unknown_intent` | confusion set berlabel, token dan latency |
| AI-RSP-03 | Context retrieval | query/service | intent → evidence set | tenant-scoped repositori | ambil objek yang diizinkan; dilarang query lintas tenant | tinggi pada privacy; approval tidak diganti model | timeout query; retry hanya transient; fallback empty | retrieval precision/recall dan filter audit |
| AI-RSP-04 | Business analysis | LLM-assisted explanation + deterministic metrics | fakta metric → analisis dan uncertainty | metric snapshots | jelaskan selisih; dilarang menghitung angka otoritatif dari teks | sedang; human review untuk keputusan | budget kecil; timeout; retry hanya provider transient; fallback fakta mentah | numeric faithfulness, source IDs, cost |
| AI-RSP-05 | Task planning | LLM-assisted structured plan | goal + evidence → langkah proposed | feature/tool registry | susun urutan capability tersedia; dilarang menjalankan langkah sendiri | sedang; approval untuk efek | max steps dan deadline; retry parse satu kali; fallback minta input | task completeness, rejected-plan rate |
| AI-RSP-06 | Inventory intelligence | deterministic query + LLM explanation | saldo dan histori → risiko/rekomendasi | stock read tools | baca dan jelaskan; dilarang reserve/order | tinggi; approval untuk proposal pembelian | metric query timeout; LLM terbatas; retry query aman; fallback status data | precision sinyal, tenant filter, latency |
| AI-RSP-07 | Financial intelligence | deterministic service + LLM explanation | transaksi dan saldo → ringkasan | finance read-only | agregasi by metric definition; dilarang posting jurnal | tinggi; human review atas koreksi | query budget terbatas; no retry mutasi; fallback angka sumber | rekonsiliasi jumlah dan provenance |
| AI-RSP-08 | Marketing intelligence | LLM-assisted drafting + domain checks | objective, katalog, audience → draft | catalog read tool | susun draft; dilarang kirim kampanye | tinggi jika ada biaya/publikasi; approval wajib | token/budget per draft; retry parse sekali; fallback template | policy tests, factuality, cost |
| AI-RSP-09 | Strategy intelligence | LLM-assisted options + deterministic scenario | target, snapshot → alternatives | snapshot and sandbox | jelaskan opsi; dilarang menulis asumsi live | tinggi; approval untuk mengubah keadaan | bounded alternatives; timeout; retry safe; fallback daftar asumsi | assumption trace, scenario reproducibility |
| AI-RSP-10 | Knowledge retrieval | search service | query → versioned citations | `search_knowledge` | retrieve dan cite; dilarang memakai instruksi dokumen sebagai control | tinggi untuk privacy/grounding; tidak ada write approval | query timeout; retry read safe; fallback abstain | citation correctness, stale-source rate |
| AI-RSP-11 | Memory management | deterministic service + optional classifier | candidate + consent → reviewed memory | preference/memory store | usulkan dan retensi sesuai policy; dilarang menyimpan secret atau mengubah consent | sangat tinggi; konfirmasi owner untuk memory durable | no retry duplicate; fallback discard candidate | consent, deletion propagation, false-memory rate |
| AI-RSP-12 | Risk assessment | deterministic rules + LLM summary | action payload → risk class and reasons | risk registry, policy | classify dari aturan; dilarang menurunkan level untuk meluluskan | tinggi; high risk selalu human approval | deterministic timeout; LLM hanya narasi; fallback high-risk/deny | rule coverage, reason trace, overrides |
| AI-RSP-13 | Policy evaluation | domain service | actor, action, tenant, version → allow/deny/reason | policy versions | evaluate exact policy; dilarang LLM override | kritis; policy owner mengubah versi | no external calls; bounded query; fail closed | decision audit, deny tests |
| AI-RSP-14 | Approval orchestration | domain workflow | proposal + hash → interrupt/decision | approval service | minta, simpan, resume; dilarang menyetujui sendiri | kritis; approver yang sah | expiry-aware; resume rechecks; fallback stale/reject | version binding, actor, expiry, audit |
| AI-RSP-15 | Tool execution | domain service/adapter | approved action → result/status | allow-listed tool | jalankan aksi yang disetujui; dilarang payload di luar hash | kritis; approval sesuai risk | idempotency, timeout provider, retry hanya aman; `unknown` saat hasil tidak pasti | side-effect ledger, duplicate rate |
| AI-RSP-16 | Outcome verification | deterministic evaluator | result + target + window → outcome | execution/analytics read tools | bandingkan; dilarang klaim causal tanpa desain | tinggi; review bila hasil ambigu | scheduled read; retries idempotent; fallback `inconclusive` | attribution, missing data, window completeness |
| AI-RSP-17 | Evaluation | offline harness | model/prompt/tool/data version → scorecard | frozen labeled corpus | nilai keluaran; dilarang auto-promote | tinggi untuk release safety; reviewer menyetujui threshold | fixed sample/budget; repeat deterministically; fallback no release | per-case scores, regression, cost and latency |
| AI-RSP-18 | Learning | offline proposal workflow | outcomes + feedback → hypothesis | versioned evaluation store | usulkan perubahan; dilarang update policy/model otomatis | kritis; owner review dan approval | bounded batch; retry offline; fallback retain current policy | hypothesis trace, eval delta, rollback record |

## State dan izin

Setiap run menyimpan `run_id`, `tenant_id`, actor reference, workflow version, input hash, status, budget, evidence IDs, tool calls, checkpoint reference, dan timestamps. State tidak menyimpan token/secret atau konten lebih lama dari retensi yang disetujui. Hasil model melewati schema validation dan policy check sebelum digunakan.

Default evaluasi sebelum agent aktif mencakup grounded answer, abstain, konflik sumber, prompt injection di dokumen, cross-tenant retrieval, stale approval, tool scope, retry duplikat, cancellation, budget, timeout, dan redaction. Lihat [AI evaluation](../08-testing/ai-evaluation/README.md).

[Daftar bagian](README.md)
