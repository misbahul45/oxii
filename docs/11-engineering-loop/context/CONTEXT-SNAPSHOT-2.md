# Snapshot 2, riwayat pemeriksaan awal

Dokumen ini merekam hasil pemeriksaan awal. Untuk status terbaru, gunakan [state eksekusi](CURRENT-EXECUTION-STATE.md) dan [laporan verifikasi](../../15-handoff/VERIFICATION-REPORT.md). Hasil awal yang gagal di bawah bukan status aktif.

```yaml
context_version: 2
delivery_stage: SPECIFICATION_AND_DATABASE_FOUNDATION
feature_groups_source: ../../registry/features.json
business_implementation_allowed: false
database_implementation_allowed: true
documentation_allowed: true
manager_merge_required: true
branch: master
alembic_head_local: 2a91d8c60f4e
```

## Tujuan

OXII adalah sistem operasi bisnis adaptif untuk UMKM Indonesia. Aplikasi akhirnya menghubungkan data operasional, rekomendasi AI, tindakan yang disetujui manusia, dan pengukuran hasil. Saat ini tim masih meninjau spesifikasi dan fondasi database. Jangan memulai halaman, endpoint, layanan, repository bisnis, graph AI atau integrasi provider tanpa assignment fitur eksplisit.

## Workspace dan baseline

- Repo: `/home/misbahul45/code/oxii`, monorepo Next.js, FastAPI, SQLAlchemy/Alembic, PostgreSQL, Redis dan QStash.
- Branch masih `master`; kerja tidak staged. Jangan stage, commit, push, merge atau deploy.
- User mengubah `.gitignore` untuk `.e2e-next`. Pertahankan perubahan tersebut.
- Root `AGENTS.md` memuat batas tahap dan protokol navigasi OXII. Baca juga AGENTS terdekat sebelum edit code.
- Gunakan registry di `docs/registry/` untuk hitungan dan hubungan. Jumlah registry masih disinkronkan.

## Hasil database

- Head lokal `2a91d8c60f4e`; `c617a30bf821` sudah diterapkan dan tidak boleh diedit.
- Ada 16 tabel foundation baru dengan RLS dan kebijakan tenant. Tabel runtime lama tetap tanpa perubahan RLS.
- Tes fondasi memeriksa metadata PK/unique/FK/index, constraint, RLS dengan role non-owner, rollback/reuse koneksi, dan dua koneksi yang berebut satu stok.
- Role lokal `oxii` adalah superuser/BYPASSRLS; kebijakan diuji dengan role disposable non-owner, bukan kredensial runtime produksi.
- `financial_transactions` adalah sumber transaksi keuangan; `jobs` tetap pemilik eksekusi; checkpoint LangGraph tetap terpisah.

## Bukti pemeriksaan terkini

Pada pemeriksaan awal, Docker lint, typecheck, build, 47 tes web, 5 tes API unit, 8 integration, smoke, dan E2E 2/2 dua kali lulus. Pemeriksaan awal `bun run check` gagal pada drift metadata OpenAPI `GET /ready`. Hasil itu sudah ditindaklanjuti pada stack Docker yang dibangun ulang.

Hasil browser E2E awal gagal setelah login dan menyimpan kredensial demo pada URL artefak. Jangan salin nilai atau tautan artefak tersebut. Setelah restart web, E2E lulus dua kali. Jangan simpulkan bahwa kegagalan awal masih berlaku.

## Arahan model dan alat

OpenCode pada gelombang awal kehabisan kuota model gratis DeepSeek dan MiniMax. Arahan terbaru memakai Luna `gpt-6-luna` untuk penulisan fitur, data, arsitektur dan handoff. Konfigurasi provider tetap tidak berubah. Jangan menyebut model/agen telah digunakan selain yang tercatat dalam handoff aktual.

Pada pemeriksaan awal, Docker CLI tidak tersedia di container API untuk `doctor` dan `infra:up`; host Compose berhasil menjalankan stack. Pemeriksaan baru setelah stack dibangun ulang lulus untuk kedua perintah. Aplikasi memakai `postgres` sebagai hostname dari jaringan Compose.

## Keputusan penting

1. `tenants` menjadi batas usaha; jangan menambah workspace kedua.
2. Tabel `DESIGN_ONLY` mempunyai rancangan relasional di `docs/06-database/DESIGN-ONLY-RELATIONS.md`, tetapi belum ada di schema.
3. RLS GUC tenant harus dipasang lokal di transaksi dan setelah autentikasi; worker membutuhkan tenant terverifikasi.
4. GUC tenant bukan identitas bertanda tangan. Credential role DB yang kompromi dapat memilih tenant lain.
5. Satu cerita aplikasi membutuhkan branch sendiri, DoR, acceptance criteria, deterministic tests, review, dan manager merge.

## Sumber canonical

Mulai dari `docs/README.md`, `docs/INDEX.md`, `docs/11-engineering-loop/CURRENT-STATE.md`, `docs/registry/implementation-tasks.json`, assignment feature, test cases, ADR, dan scoped `AGENTS.md`. Bukti test ada di `docs/15-handoff/VERIFICATION-REPORT.md`; jika hasil berbeda, update kedua dokumen setelah memeriksa output nyata.
