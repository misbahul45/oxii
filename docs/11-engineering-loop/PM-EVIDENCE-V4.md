# Matriks bukti PM V4

Baseline master `a7f9c33` (PR #5 identitas, #7 sesi, #6 paket). Putaran ini menutup integrasi kontrak yang menahan 20 tugas PM pada kolom Langganan, plus dua tugas D3 pemblokir yang dikerjakan langsung atas izin owner. V = VERIFIED, I = IMPLEMENTED_UNVERIFIED, P = PARTIAL, X = EXTERNAL_DEPENDENCY, N = NOT_APPLICABLE. Lihat [V3](PM-EVIDENCE-V3.md) untuk matriks per kolom sebelumnya dan [batas penyedia](../15-handoff/PM-SAAS-REPORT.md#handoff-penyedia).

## Perubahan kontrak yang dikonsumsi

| Kontrak | Sumber | Dikonsumsi oleh | Bukti |
|---|---|---|---|
| Katalog plan FG-37 (`PlanEntitlement`, `repository.catalog`) | TASK-PLN-001 (D3, master) | `DevelopmentMeter` dev: kuota, entitlement, jendela reset dari revisi plan; `DEVELOPMENT_AI_PLAN_CODE=TRIAL`; plan hilang atau entitlement `ai.run` nonaktif ditolak tanpa fallback | 25 tes unit meter + 1 tes integrasi `test_development_meter.py` lulus |
| Langganan per bisnis (`billing_subscriptions`, `rights_subscription`) | TASK-SUB-001 (dikerjakan PM atas izin owner) | `SubscriptionMeter` produksi: resolver konteks agen membaca hak langganan + snapshot plan + agregat kuota; `UsageMeter` billing menjadi `ai_usage_provider` produksi | 1 tes integrasi `test_subscription_meter.py`: tanpa kepemilikan tertolak, tanpa langganan tertolak, hak TRIAL 50 terbaca, akun tanpa kepemilikan tertolak |
| Metering kuota (`billing_usage_records`, reservasi atomik) | TASK-MTR-001 (dikerjakan PM atas izin owner) | `POST /api/v1/usage` + `finish`; retry operation sama DUPLICATE; konkurensi tidak melampaui batas | 8 reserve paralel terhadap kuota 1 menghasilkan tepat 1 RESERVED + 7 REJECTED; 4 reserve HTTP dengan key sama menghasilkan 1 RESERVED + 3 DUPLICATE |
| Identitas dua peran (kepemilikan terverifikasi, sesi platform) | TASK-IDN-001 + TASK-SES-001 (D1, master) | Fixture uji PM (`workspace_case.py`): akun ADMIN hidup di tenant platform; skenario USER memakai membership + kepemilikan sesuai kontrak provisioning D1 | 4 tes `test_price_execution.py` lulus kembali (regresi dari kontrak D1 baru diperbaiki pada sisi tes, tanpa melemahkan pemeriksaan) |
| Embedding nyata (OpenAI-compatible) | Provider Flaz `text-embedding-3-small` | `OpenAIEmbeddingProvider` (1024 dimensi, parameter `dimensions` diverifikasi live 512/1024); indexing lewat seam `apply_with_vectors` + `perform(embedder=...)`; retrieval hybrid di `chat_router` | Live: publish menyimpan 1 vektor terindeks; ranking hybrid menghasilkan skor semantik 0,5082 pada kueri parafrasa; 17 tes unit baru lulus |

## Status kolom Langganan (semua 20 tugas PM)

Kolom berubah dari X (menunggu D3) menjadi terintegrasi lokal: keputusan entitlement `ai.run`, status langganan, dan reservasi atomik kini dibaca dari modul billing FG-37 di jalur produksi (`SubscriptionMeter` + `UsageMeter`) dan jalur pengembangan (`DevelopmentMeter` berbasis plan). Migrasi `c4f9a2d81e73` menegakkan periode aktif tidak bertumpuk (kunci baris + constraint eksklusi GiST). Langganan trial dimulai eksplisit dan idempoten lewat `POST /api/v1/subscriptions` (badan kosong); wiring otomatis di provisioning FG-04 dicoba lalu ditarik kembali karena bertentangan dengan kontrak `GET /subscriptions/current == 404` sebelum trial dan membuat provisioning bergantung pada katalog plan. Seam `ensure_trial_for_business` tetap tersedia untuk alur pembayaran.

## Hasil pengujian putaran ini (dijalankan, bukan klaim)

| Pemeriksaan | Hasil |
|---|---|
| Unit API penuh | Lulus (exit 0) |
| Unit web | 404 lulus (59 berkas) |
| Integrasi target meter, langganan, kuota, eksekusi harga | Lulus semua |
| `bun run generate:api` + `--verify` | Sinkron, 84 path |
| Typecheck web + lint | 0 error (2 warning pra-ada) |
| ruff + mypy --strict berkas yang diubah | Bersih |
| Migrasi `upgrade head` dua kali | Tanpa error |
| Embedding live end-to-end | Terverifikasi |
| Integrasi penuh | 13 kegagalan tersisa, seluruhnya alur pemilihan/perpindahan workspace dan tim lama yang sudah dipensiunkan (endpoint `/switch` 410); milik D1/D3, tidak menyentuh bukti PM |

## Sisa yang belum selesai (jujur)

- Sisi web `apps/web/src/features/billing` untuk SUB-001/MTR-001 (tampilan langganan dan kuota) belum dikerjakan.
- Endpoint callback pembayaran (API-PAY-001, TASK-PAY-001) belum ada; transisi `verify_payment`/`fail_payment`/`recover_payment` sudah tersedia di service.
- Penjadwalan `expire_subscription` (cron/QStash) belum terpasang.
- 13 tes integrasi alur workspace/tim dipensiunkan masih gagal di master dan menunggu keputusan pensiun tes milik D1/D3.
- Verifikasi pratinjau/produksi (deploy Vercel, katalog plan produksi, provider pembayaran) tetap di luar lingkup lokal.
