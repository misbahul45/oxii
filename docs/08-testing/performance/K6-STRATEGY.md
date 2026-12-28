# Strategi k6

## Jenis pengujian

| Jenis | Tujuan | Bentuk awal |
|---|---|---|
| Smoke | pastikan script dan endpoint dapat dipanggil | 1 VU, 1 menit, dataset kecil |
| Baseline | mengukur kapasitas stack tanpa lonjakan | 1–5 VU, 5 menit, tiga run identik |
| Load | uji beban operasi yang diperkirakan | ramp bertahap menurut workload profile |
| Stress | menemukan titik layanan memburuk | naik bertahap sampai SLO gagal; berhenti sesuai stop condition |
| Spike | menguji kenaikan mendadak | baseline lalu spike terukur dan recovery |
| Soak | menemukan kebocoran resource/queue | laju stabil 30–60 menit lokal |
| Scalability | membandingkan satu variabel kapasitas | ubah pool/instance satu per run |
| Concurrency | uji perebutan saldo atau approval | transaksi berbeda pada satu resource terbatas |
| Recovery | uji kembali ke sehat setelah beban | hentikan arrival, amati drain queue dan error |

## Aturan eksekusi

Jalankan di Docker dev yang terisolasi dengan tenant sintetis. Jangan target production, jangan memanggil model berbayar, dan jangan mengirim write tanpa idempotency fixture. Jalankan correctness check sebelum dan sesudah beban. Hentikan saat isolasi tenant gagal, saldo atau ledger menyimpang, approval salah, atau layanan lokal kehilangan health.

Pisahkan API acceptance, queue delay, worker time, model latency, dan end-to-end completion. Jangan laporkan satu angka gabungan sebagai API latency.

[Model workload](WORKLOAD-MODEL.md)
