# Ruang percakapan Copilot

Branch awal `feat/fg06-conversational-workspace` dari `ad976f1`. Perubahan `docs/repomix-output.xml` sudah ada sebelum pekerjaan ini.

## Catatan fase

1. Inventaris. Endpoint Copilot lama khusus development, model terstruktur dan riwayat hanya di halaman. API jobs memakai LangGraph, job events serta adapter pemrosesan terpisah. Penyedia identitas dan kuota produksi belum terdaftar.
2. Kontrak. RLS, identitas sesi, pemilik bisnis dan persetujuan pemrosesan diperiksa di server. Ledger menyimpan 1 baris per run di workspace_records. Kunci pengguna, tenant, percakapan dan pertanyaan diverifikasi untuk replay. Tidak ada migrasi tabel.
3. Persistensi. GET /api/v1/copilot/runs membaca 50 run terbaru milik pengguna dalam tenant aktif. PATCH menyimpan nama dan arsip. POST menerima conversation_id dan question, memakai Idempotency-Key UUID sebagai run_id. Event SSE v1 memuat run_id, seq, kind, at dan payload. Identitas event berupa pasangan run_id dan seq. Teks model berasal dari astream, terpisah dari hasil alat. Stream dibatasi 75 detik dan 16.000 karakter. Koneksi terputus dapat membaca ulang snapshot tersimpan, tanpa mengulang model. Respons parsial tidak menyiratkan pekerjaan di latar belakang.
4. Percakapan. SSR memuat riwayat dengan sesi server. Uji browser memeriksa streaming, muat ulang, kutipan dan penolakan saat bukti tidak cukup. Metadata mendukung pencarian, penamaan dan arsip.
5. Tampilan aktivitas. Jawaban host dan kutipan dipisahkan dari daftar aktivitas. Nilai omzet dihitung dari pesanan terpenuhi menurut zona waktu bisnis.
6. Panel. Uji keyboard mengubah lebar dari 50 ke 55 persen, tombol perluas dan pulihkan berfungsi, lebar 390 piksel tidak meluap.

7. React Flow. Node memakai event run, alat, agen, worker dan jawaban yang tersedia. Dagre mengatur posisi. Inspector hanya tampil setelah simpul dipilih. Setiap jawaban mempunyai tautan ke prosesnya sendiri.
8. Proyeksi. Uji Chromium host, satu sampel DeepSeek di development sebelum integrasi supervisor. Pada 2.066 ms sejak navigasi ada 3 simpul dan 2 garis, 5.128 ms teks jawaban terlihat, 5.982 ms tombol berhenti menghilang, 6.062 ms ada 4 simpul dan 3 garis. Setelah refresh 4 simpul kembali. Tidak ada penggantian garis selama delta teks. 40 tes web Copilot, 35 tes API terpilih, TypeScript dan Ruff lulus. Uji ini belum membuktikan worker latar belakang.

9. LangGraph. Supervisor memilih pembaca omzet dan harga dari registri. Dua tugas Send dapat aktif bersamaan. Sesi basis data diserialisasi sebentar per permintaan untuk melindungi transaksi, termasuk savepoint pada tes. Penggabungan menunggu seluruh cabang. Ini adalah worker dalam permintaan, bukan job QStash. Uji langsung dua sumber menghasilkan 8 simpul, jawaban terlihat 1.525 ms sebelum tombol berhenti menghilang pada satu sampel. Setelah refresh masih ada 8 simpul. Tidak ada overflow horizontal halaman atau kanvas pada lebar 360, 390, 768, 1024, 1280, 1440 dan 1920. Enam uji model grafik dan 37 uji API terpilih lulus.

Tab Tugas menampilkan job melalui listJobs dan getJobEvents. Browser host memuat tab tersebut. Tidak ada klaim bahwa setiap run percakapan menjadi job. Rekaman uji ulang menunjukkan 7 simpul dan 7 garis selama respons, lalu 8 simpul dan 8 garis setelah dua sumber digabungkan.

10. Kontrak D2. FG-18 dan FG-19 masih memerlukan penyedia price_sandbox.compare. Request internal berisi tenant_id, owner_id, run_id, sku, amount dalam rupiah, version, percent dan cost per unit. Penyedia harus memeriksa ulang versi dan akses, membekukan baseline, lalu mengembalikan request yang sama, snapshot_id, scenario_id, price, baseline_margin dan scenario_margin. Tolak hasil yang tidak terikat ke request. Tanpa biaya tetap draft sesuai BR-SIM-001. Tanpa penyedia tampilkan unavailable. Tidak menerbitkan event sandbox.simulated.v1, menulis harga atau mengizinkan eksekusi dari chat. Uji kontrak memakai test double di tests/unit saja. 38 tes API terpilih lulus.

11. Kanvas simulasi harga. Chromium host menampilkan harga COF-01 Rp18.000 versi 1. Biaya Rp10.000 dikirim sebagai asumsi dan menghasilkan status unavailable. Uji komponen memastikan permintaan menyertakan SKU dan versi. Grafik perbandingan hanya menerima hasil berstatus simulated yang cocok dengan input.
12. Penilaian. PATCH /copilot/runs menerima run_id dan feedback berupa rating up atau down, reason, comment, atau null untuk mencabut. Satu penilaian per jawaban selesai. Riwayat event tidak dimodifikasi. POST dengan revision_of memeriksa kepemilikan, pertanyaan dan percakapan, lalu membaca ulang sumber. Status pemeriksaan ulang membedakan perubahan, nilai sama dan data tidak sebanding. Uji integrasi PostgreSQL membuktikan idempotensi, revisi terpisah, pencabutan dan isolasi. OpenAPI 75 path sinkron.

13. Evaluasi otomatis. Satu nominal rupiah pada jawaban omzet dibandingkan dengan sumber tunggal. Ketidakcocokan menghasilkan pertanyaan peninjauan nonaktif. Kondisi lain tidak diberi nilai kebenaran. Tidak ada pelatihan, perubahan prompt atau publikasi otomatis. Outcome tetap memerlukan eksekusi dan periode pengukuran terverifikasi.
14. Konteks percakapan. Pertanyaan lanjutan seperti “Kalau bulan lalu?” memakai omzet hanya jika sumber sebelumnya adalah omzet. Baca ulang pesanan sesuai zona waktu usaha. Preferensi terkonfirmasi dicek lagi terhadap versi sumber, digest dan pencabutan. Jangan menganggap preferensi sementara sebagai kebijakan.
15. Standar Bisnis. Navigasi /memory membuka pencarian subjek dan versi sumber, pratinjau, konfirmasi serta pencabutan. Revisi dokumen tetap di Pengetahuan. “Mulai sekarang diskon maksimal 15%” hanya menghasilkan draf. Pengecekan diskon menggunakan standar terkonfirmasi dan menolak konflik. Belum ada aktivasi lintas domain melalui FG-34.
16. Kebijakan oxii-business-v2 membedakan omzet dari laba, pesanan terpenuhi dari seluruh pesanan, data historis dari proyeksi dan rating dari bukti. Respons model membawa metadata versi. Validasi teks tidak menjamin kebenaran semua pernyataan model.
17. Tombol dokumen memakai publikasi FG-26 yang ada. Sukses mengisi draf pertanyaan dengan subjek. Pengguna tetap mengirim pertanyaan sendiri. File media FG-25 belum tersedia di chat.
18. Di development dan test, “Tampilkan usulan harga” memuat maksimal 10 usulan nyata. Pemilik harus meninjau dan mengonfirmasi. Pemeriksaan versi, payload, harga, owner dan tenant mendahului pemanggilan Approve melalui perform. Persetujuan terpisah dari eksekusi operator. Saat riwayat dibaca ulang, bukti eksekusi harus cocok dengan proposal, versi dan keputusan. Uji PostgreSQL memastikan harga belum berubah setelah persetujuan, replay idempoten dan bukti baru tersedia sesudah eksekusi terpisah.
19. Panel mendukung keyboard, Escape, fokus dan riwayat per jawaban. Markdown Copilot tidak memuat gambar eksternal. SSE menolak urutan terputus dan memeriksa terminasi. Kinerja dibatasi penulisan ulang JSONB setiap delta dan histori 50 run. Belum ada pengukuran beban produksi.

## Pengaturan lokal

Gunakan `apps/api/.env` yang diabaikan Git. `LLM_PROVIDER=openai` menandai protokol. `LLM_MODEL=deepseek-v4-flash` dan `OPENAI_API_BASE_URL=https://ai.flaz.id/v1` memilih model serta gateway. Isi OPENAI_API_KEY hanya di server. Uji sintetik di gateway memeriksa JSON terstruktur dan stream. Klien OXII juga diuji melalui BFF, FastAPI dan database. Jangan sertakan rahasia atau transkrip pengguna dalam bukti.

Di development, DEVELOPMENT_AI_WORKSPACE dan DEVELOPMENT_AI_DAILY_LIMIT mengaktifkan kuota khusus akun owner pada satu slug. Konfigurasi lokal yang diuji memakai pm-evidence dan 30 permintaan per hari. Setiap reservasi termasuk kegagalan memakai satu slot. Pemrosesan membutuhkan consent. Grant uji TRIALING ini hanya untuk development dan tidak membuktikan status billing. Preview dan produksi tetap membutuhkan agent_context_factory dan ai_usage_provider yang sah. Tes otomatis perlu lingkungan terisolasi agar tidak membebankan biaya model untuk fixture.

Jalankan `docker compose -f compose.yaml -f compose.dev.yaml up -d --no-deps --force-recreate api` setelah mengganti konfigurasi pada stack yang sudah aktif. Jalankan uji unit dan integrasi dengan konfigurasi test terpisah. Gunakan `bun run generate:api -- --verify` di container untuk memeriksa OpenAPI dan klien.

## Matriks penerimaan lokal

| Kemampuan | Status | Bukti | Batas atau dependensi |
|---|---|---|---|
| Percakapan, streaming dan SSR | VERIFIED | Chromium host, Flaz DeepSeek, replay PostgreSQL, development.spec.ts | 50 run terbaru. Pemutusan respons tidak otomatis membuat job |
| Panel React Flow dan percabangan | VERIFIED | Rekaman dua alat, tes graph-model, inspector dan refresh | Worker LangGraph membaca sumber, tidak mewakili model terpisah |
| Pemantauan job | PARTIALLY_IMPLEMENTED | Tab Tugas, 5 tes komponen dan smoke terisolasi | Belum ada konversi percakapan panjang menjadi job tahan putus |
| Digital Twin, simulasi dan perbandingan | PARTIALLY_IMPLEMENTED | Uji binding harga, asumsi dan input, browser menunjukkan unavailable | D2 FG-18 dan FG-19, belum ada kalkulasi skenario live atau pembuatan proposal dari hasil |
| Penilaian dan revisi | VERIFIED | PATCH 200, reload, revisi tidak dinilai dan jawaban sebelumnya tetap bernilai negatif | Tidak ada transfer rating antarversi |
| Evaluasi otomatis | PARTIALLY_IMPLEMENTED | test_chat_evaluation.py | Pemeriksaan nominal terbatas, belum ada regresi offline otomatis, pembelajaran produksi atau kaitan outcome D2 |
| Konteks dan standar | PARTIALLY_IMPLEMENTED | Tes kalender, diskon, pemilihan sumber, konfirmasi dan pencabutan | D1 FG-34 untuk aktivasi kebijakan lintas layanan. Draf Copilot tidak dipublikasikan otomatis |
| Dokumen | PARTIALLY_IMPLEMENTED | 11 tes pengunggah dan dialog Chromium | Publikasi pengetahuan berbasis teks. Gambar, audio dan OCR memerlukan D3 FG-25 |
| Persetujuan | PARTIALLY_IMPLEMENTED | test_chat_approval.py dengan PostgreSQL dan operator terpisah | Hanya proposal harga development. Eksekusi kampanye dan integrasi produksi belum tersedia |
| Kesiapan produksi | EXTERNAL_DEPENDENCY | Registry dan hasil smoke terpisah | D1 identitas dan D3 hak akses serta kuota produksi. Akun demo job tidak mendapat grant pm-evidence |

## Alokasi dan bukti

18 tugas historis PM menjadi 20 di registri. Seluruh 20 masih INTEGRATION_PENDING. Tidak ada penerimaan produksi baru. D1 memiliki 21 tugas aktif, D2 36 dan D3 19 setelah mengecualikan baris RETIRED. Tidak ada perubahan status pekerjaan developer. Mistral Large 4 mengerjakan ledger. Mistral 5 Flash mengerjakan streaming, riwayat, grafik, pemantauan job, masukan dan pemilihan sumber. Astra mengintegrasikan dan memverifikasi hasil. Angka uji adalah hasil per suite, bukan angka tugas yang diterima.

Rujukan [matriks PM sebelumnya](PM-EVIDENCE-V3.md), [alokasi](../10-project-management/MASTER-TASK-ALLOCATION.md) dan [registri](../registry/implementation-tasks.json).
