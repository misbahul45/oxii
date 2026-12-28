# CRITICAL-PATH

## Jalur hard terpanjang

Hard dependency DAG terkini memiliki jalur terpanjang tanpa bobot:

`FG-02 → FG-04 → FG-33 → FG-34 → FG-22 → FG-23 → FG-24 → FG-30`

Jalur ini menghubungkan identitas, workspace, team, policy, approval, execution, outcome, dan learning. Angka 7 berarti jumlah edge hard, bukan hari atau estimasi delivery. Durasi belum diukur.

## Jalur data yang sensitif terhadap kontrak

Kebutuhan data operasional berjalan pada jalur berbeda:

`FG-04 → FG-13 → FG-14 → FG-10 → FG-17 → FG-18 → FG-07 → FG-09`

Edge FG-14→FG-10 dan FG-10→FG-17 merupakan kontrak, bukan hard dependency. Katalog, stok, order, analitik dan strategi dapat dirancang terpisah. Runtime order/analytics tidak diintegrasikan sampai receipt stok dan ledger order terversi diterima. Finance→analytics juga contract-only.

Outcome memerlukan execution hard dan metric snapshot contract dari analytics. Karena itu FG-24 menunggu dua interface yang berbeda. Lihat [registry detail](../registry/dependencies.json), jangan simpulkan jadwal dari panjang jalur.

Refresh jalur bila hard edges berubah. Gunakan topological sort dan periksa cycle sebelum menyetujui perubahan dependency.

[Daftar bagian](README.md)
