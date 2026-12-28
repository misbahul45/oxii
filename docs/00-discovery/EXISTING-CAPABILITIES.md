# Kapabilitas yang sudah ada

Dokumen ini memisahkan kerangka produk dari runtime yang dapat dibuktikan di repo. Feature group FG-01 sampai FG-39 adalah ruang lingkup yang ditentukan, bukan bukti modulnya sudah tersedia.

| Area | Keadaan yang dapat diverifikasi | Batas klaim |
|---|---|---|
| Web | aplikasi Next.js App Router tersedia | halaman produk yang sudah ada bukan implementasi 39 feature group |
| API | FastAPI dan jalur health/readiness tersedia | endpoint kesiapan tidak membuktikan alur domain |
| Persistensi | SQLAlchemy dan Alembic, PostgreSQL sebagai sumber data | tabel fondasi tidak berarti use case transaksi telah dibuat |
| Pekerjaan | Redis untuk koordinasi lokal dan QStash untuk dispatch produksi | tidak ada worker produksi yang hidup tanpa job terdaftar dan bukti dispatch |
| AI | dependensi LangGraph dan adapter provider tersedia di stack | dependensi tidak membuktikan agent, prompt, atau evaluasi berfungsi |
| Kontrak | OpenAPI menjadi sumber klien API | klien terhasilkan; jangan edit manual |
| Pemeriksaan | unit, integration, E2E, smoke, dan pemeriksaan kontrak memiliki jalur repo | hasil harus dicatat per commit dan per perintah |

Rincian implementasi yang berubah mengikuti kode. Rincian kebutuhan mengikuti [feature registry](../registry/features.json) dan spesifikasi per feature.

[Daftar bagian](README.md)
