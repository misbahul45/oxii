# Matriks bukti PM V4

Arsip sebelum [penerimaan V5](PM-EVIDENCE-V5.md). Batas rilis di bawah menggambarkan keadaan saat V4.

Baseline master `299570c` dan perubahan lokal pada `fix/pm-subscription-readiness`. Sebanyak 18 tugas historis dan dua tambahan CTX serta EVL berstatus IN_REVIEW. Bukti di bawah mencakup skenario lokal. Penerimaan akhir dan pengujian produksi masih terbuka. [Matriks sebelumnya](PM-EVIDENCE-V3.md) mencatat cakupan awal.

## Bukti per kelompok tugas

Nama berkas mengacu ke `apps/api/tests`. Untuk pasangan 001 dan 002, uji mencakup alur bersama. Uji browser berada di `apps/web/e2e/development.spec.ts`.

| Tugas | Perilaku yang diuji | Berkas bukti | FG | Cakupan browser | Langkah berikutnya |
|---|---|---|---|---|---|
| TASK-CTX-001 | Penolakan sebelum model dan saat validasi ulang, tanpa reservasi kuota | test_graph_access.py, test_subscription_meter.py | FG-06 | Job demo di browser, penolakan lewat unit | Uji job berkuota lewat antrean Preview |
| TASK-KNO-001 / TASK-KNO-002 | Publikasi, pencarian, arsip dan isolasi | test_knowledge_search.py, test_pm_evidence.py | FG-26 | Publikasi, unggah dan cari. Arsip diuji di API | Uji arsip dan pengindeksan pada penyedia Preview |
| TASK-COP-001 / TASK-COP-002 | Akses, riwayat, streaming dan validasi ulang kutipan | test_chat_access.py, test_chat_ledger.py, test_chat_stream.py, test_evidence_flow.py | FG-06 | Kutipan dan jawaban tanpa bukti | Uji streaming bermeter dengan penyedia nyata |
| TASK-ACT-001 / TASK-ACT-002 | Pengajuan, pembatalan dan validasi persetujuan | development.spec.ts, test_chat_approval.py | FG-21 | Ajukan dan batalkan | Verifikasi alur konfirmasi USER di Preview |
| TASK-MEM-001 / TASK-MEM-002 | Konfirmasi dan pencabutan memori bersumber | development.spec.ts | FG-28 | Konfirmasi dan cabut | Periksa pencabutan lintas sesi di Preview |
| TASK-EXE-001 / TASK-EXE-002 | Eksekusi setelah persetujuan dan pengulangan langkah gagal | test_price_execution.py | FG-23 | Belum diuji di browser | Uji perintah terisolasi setelah persetujuan dan retry |
| TASK-SIG-001 / TASK-SIG-002 | Bukti pendapatan dan persistensi pengakuan | test_signal_flow.py | FG-20 | Tinjau dan akui | Verifikasi sumber metrik FG-17 di Preview |
| TASK-LRN-001 / TASK-LRN-002 | Evaluasi hasil, hipotesis dan tinjauan | test_learning_flow.py | FG-30 | Belum diuji di browser | Uji evaluasi FG-24 dan tinjauan hipotesis di browser |
| TASK-KGR-001 / TASK-KGR-002 | Tautan produk dengan bukti terbit | test_product_evidence.py | FG-27 | Pemilihan produk ambigu | Periksa sumber produk terverifikasi di Preview |
| TASK-PER-001 / TASK-PER-002 | Simpan dan pulihkan preferensi | test_personalization_flow.py | FG-29 | Simpan, muat ulang dan reset | Uji preferensi dengan akun USER di Preview |
| TASK-EVL-001 | Evaluasi agen dan percakapan | test_agent_evaluation.py, test_chat_evaluation.py | FG-06 | Uji otomatis tanpa UI khusus | Ulangi evaluasi dengan model yang dipilih |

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

## Verifikasi lokal

| Pemeriksaan | Hasil |
|---|---|
| `bun run check` | 731 unit API dan 416 unit web lulus, 84 path OpenAPI sinkron, typecheck dan build produksi lulus, dua peringatan lint |
| `bun run format:check` | 307 file API dan pemeriksaan Prettier lulus |
| Playwright `development.spec.ts` | 12 dari 12 lulus termasuk redirect login dari billing |
| Integrasi Docker `bun run test:integration --force` | 186 lulus dengan satu peringatan Pydantic |
| `bun run check:ci` setelah perapian format | Exit 0. Pemeriksaan format, lint, tipe, kontrak, build, unit, 186 integrasi dengan dua peringatan dan smoke lulus |
| Playwright tambahan pada `/billing` | Akun lama `owner` ditolak 403. Akun USER lokal dengan email uji dan bisnis terverifikasi mendapat 404 sebelum trial, 200 saat memulai dan 200 setelah muat ulang. Kuota tetap terlihat |
| Smoke terisolasi | Login, job dan event lulus setelah API siap. Percobaan pertama saat startup menerima 502 |
| Playwright `plans.spec.ts` | Tiga skenario lulus untuk sesi, formulir login dan larangan perubahan katalog oleh USER. Mutasi ADMIN di luar pengujian ini |
| Langganan | Periode kedaluwarsa dan pembayaran tertunda tidak menampilkan kuota. BFF menolak field tambahan dari upstream |
| Akses USER | Pemilik terverifikasi dapat memakai bukti bisnis. Kepemilikan karantina dan bukti yang sudah diarsipkan ditolak |

## Catatan pelaksanaan

Fase regresi lintas tugas setelah TASK-CTX-001. Mistral 5 Flash menangani validasi BFF dan pemetaan penolakan LangGraph. Mistral Large 4 memeriksa meter serta isolasi. Perubahan utama ada di `workspace/operations.py`, `orchestration/graph.py`, `billing/service.py`, modul eksekusi, pembelajaran, graf produk, `core/config.py`, halaman dan BFF langganan, beserta uji terkait. Perbaikan format lintas modul mengikuti keluaran Ruff dan Prettier.

Rantai akses dimulai dari identitas dan kepemilikan bisnis D1, hak paket dan kuota D3, lalu konteks agen PM. Langkah berikutnya adalah verifikasi Preview terisolasi setelah konfigurasi tersedia.

## Batas rilis

- Pengujian regresi menggunakan model uji terisolasi. Bukti embedding live pada tabel kontrak berasal dari putaran sebelumnya.
- Router workspace lama hanya aktif dalam development dan test. Uji alur tersebut belum membuktikan akses di produksi.
- Konfigurasi Preview belum tersedia saat pemeriksaan. Production belum memuat `LLM_MODEL`, `OPENAI_API_BASE_URL` dan `OPENAI_API_KEY` untuk Flaz. Ikuti [panduan rilis](../DEPLOYMENT.md) sebelum promosi.
- Callback pembayaran TASK-PAY-001 dan penjadwalan kedaluwarsa belum terpasang. Pembacaan hak memeriksa periode tanpa menunggu scheduler.
- TASK-SUB-001 dan TASK-MTR-001 tetap ber-PIC D3. PM mengerjakan dependensi ini atas izin pemilik. Keduanya menunggu tinjauan.
