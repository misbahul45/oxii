# Model workload

Setiap skenario memakai profile berikut dan mengubah parameter secara eksplisit.

| Profile | VU/arrival awal | Durasi | Ramp-up/down | Think time | Throughput yang dikonfigurasi | Penggunaan |
|---|---:|---:|---|---|---|
| smoke | 1 VU | 1 menit | 10 detik / 10 detik | 1–3 detik | 1 iteration/s | konektivitas dan script |
| baseline | 5 VU | 5 menit | 1 menit / 1 menit | 2–5 detik | 5 iterations/s | kapasitas beban ringan |
| standard | 10 VU | 10 menit | 2 menit / 2 menit | 1–5 detik | 10 iterations/s | baca/tulis rutin |
| stress | 10 → 50 VU | maksimal 10 menit | 2 menit per tahap / 2 menit | 0–2 detik | 10 → 50 iterations/s | kapasitas dan batas gagal |
| spike | 5 → 30 → 5 VU | total 5 menit | spike 30 detik | 0–2 detik | 5 → 30 → 5 iterations/s | recovery lonjakan |
| soak | 5 VU | 30 menit awal | 2 menit / 2 menit | 2–5 detik | 5 iterations/s | leak dan backlog |
| contention | 20 VU pada satu key sintetis; juga kontrol key terpisah | 2 menit | 30 detik / 30 detik | 0–1 detik | 20 iterations/s | stock/approval locking |

Throughput tersebut adalah target arrival rate awal, bukan hasil ukur. Muat data sebelum run dan simpan seed. Gunakan key unik untuk create; contention hanya berbagi resource ketika tujuan test memang konflik. Catat actual iteration rate, tidak hanya configured VU.

[Skenario](SCENARIO-REGISTRY.md)
