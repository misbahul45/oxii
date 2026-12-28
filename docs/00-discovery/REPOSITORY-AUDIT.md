# Audit repo

## Batas pemeriksaan

Audit ini memakai struktur repo, instruksi engineering, konfigurasi paket, dan sumber aplikasi pada workspace. Ia tidak menjalankan pemeriksaan produksi dan tidak menyatakan bahwa seluruh spesifikasi tersedia di runtime.

## Temuan struktural

| Temuan | Implikasi |
|---|---|
| `apps/web` dan `apps/api` dikembangkan serta dirilis terpisah | perubahan HTTP harus kompatibel selama kedua aplikasi belum aktif pada versi yang sama |
| kontrak API diturunkan dari OpenAPI | perubahan kontrak dimulai pada schema API lalu `bun run generate:api` |
| PostgreSQL adalah sumber data tahan lama | Redis tidak boleh menjadi satu-satunya catatan transaksi atau approval |
| local development memakai signed receiver yang sama; provider default `local_test` | jangan menjalankan QStash host binary atau menganggap endpoint lokal aman tanpa bukti containment |
| unit, integration, E2E, smoke, dan contract check punya perintah repo | jalankan di Docker dev sesuai aturan proyek dan catat status tiap pemeriksaan |
| dokumentasi feature menjabarkan backlog 39 kelompok | backlog bukan daftar kemampuan yang sudah berjalan |

## Ruang kerja pada pemeriksaan

`git status` menunjukkan perubahan dokumentasi, skema basis data, dan test fondasi yang sudah ada. Perubahan tersebut milik pekerjaan lain dalam run ini. Dokumen ini tidak mengklaim siapa yang membuat tiap perubahan dan tidak menjadikannya baseline bersih.

## Pemeriksaan saat task dimulai

- Branch yang tampak: `master` mengikuti `origin/master`.
- Ada file tracked yang berubah dan direktori dokumentasi baru.
- Periksa ulang `git status` sebelum edit dan sebelum melaporkan hasil.
- Jangan stage, commit, checkout, reset, atau menimpa pekerjaan paralel.

[Daftar bagian](README.md)
