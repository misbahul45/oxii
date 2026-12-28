# Rencana Agile

## Cara kerja

Kerja direncanakan dalam sprint dua minggu. Cerita adalah unit estimasi dan review; task teknis tetap tertaut ke cerita induknya. Backlog diprioritaskan menurut kesiapan, nilai pengguna, risiko, dan dependensi keras yang tercatat pada [registri dependensi](../registry/dependencies.json). Cerita dengan kontrak lintas fitur dapat berjalan paralel pada desain dan uji kontrak, tetapi wiring runtime menunggu kontrak yang dibutuhkan.

Perencanaan tidak menganggap estimasi sebagai komitmen. Story point mengurutkan beban relatif, bukan hari kerja. Pemilik cerita mengusulkan estimasi, tim mengkalibrasi pada refinement, dan kapasitas hanya diubah setelah throughput sprint nyata tersedia. Tidak ada velocity historis yang diklaim pada baseline ini.

## Ritme

- Refinement: periksa outcome, batas, dependensi, skema, BDD, risiko, dan ukuran cerita.
- Planning: ambil hanya item berstatus Ready sampai batas kapasitas sementara.
- Daily sync: laporkan hasil sejak sync sebelumnya, blocker, dan langkah berikutnya.
- Review: demo hasil yang dapat dijalankan beserta bukti dan keterbatasannya.
- Retro: catat satu atau lebih perubahan proses yang dapat diuji pada sprint berikutnya.

## Alur status

`NOT_STARTED → READY → IN_PROGRESS → IN_REVIEW → DONE`. Blocker dicatat dengan pemilik dan kondisi pembuka; jangan memindahkan item ke `DONE` hanya karena kode sudah ditulis. Status registry tetap menjadi sumber kebenaran.

## Kapasitas awal

Gunakan batas perencanaan sementara **10 story points per sprint dua minggu** sampai satu sprint selesai dan throughput aktual dapat dihitung. Angka itu batas percobaan, bukan bukti velocity. Kurangi kapasitas untuk cuti, on-call, review, QA, dan pekerjaan lintas fitur. Sprint pertama pada [rencana sprint](SPRINT-PLAN.md) tetap usulan dan belum dimulai. Kandidat stories harus lulus DoR dahulu, lalu PM menyepakati total setelah kapasitas nyata setiap peran diketahui.

## Pembagian workstream

- Identity dan workspace: Backend Engineer memimpin autentikasi/workspace; Frontend Engineer menangani discovery dan alur layar setelah kontrak disetujui; QA menyiapkan jalur positif, recovery, dan authorization.
- Operasi: Backend Engineer per fitur; Database Engineer menjadi satu-satunya koordinator Alembic; QA memvalidasi transaksi dan concurrency; Frontend Engineer menyambungkan UI setelah API contract stabil.
- Data dan agen: AI Engineer menyiapkan retrieval/evaluation plan; Backend Engineer memiliki batas eksekusi; Security Reviewer menilai authorization, consent, dan audit; QA menjaga evidence dan reproduksibilitas.
- Konektivitas/platform: Backend Engineer memiliki import/ledger; DevOps Engineer meninjau provider, secret, callback dan observability; Product Owner menetapkan prioritas external dependency.

Satu orang dapat memegang lebih dari satu peran. Tabel ini membagi tanggung jawab, bukan menugaskan nama atau mengasumsikan kapasitas.
