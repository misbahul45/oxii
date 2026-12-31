# TEST-COVERAGE-MATRIX

## Arti status

IDs di bawah adalah cakupan yang direncanakan dan tercatat di feature test plan. `ID terdaftar` tidak berarti test sudah ada atau lulus. Bukti aktual terbaru di [strategi test](TEST-STRATEGY.md) mencatat web 47/47 unit tests, API 5 unit tests lulus, 12 integration tests lulus, smoke lulus, dan E2E 2/2 dua kali. Foundation database mencakup 8 dari 12 integration tests. E2E hanya mencakup subset yang belum dipetakan ke seluruh journey. Coverage yang tersedia mengukur kode saat ini, bukan backlog fitur.

| Jenis | ID di registry | Status bukti pada sesi ini |
|---|---|---|
| BDD | `BDD-{domain}-001+` | spesifikasi; test bisnis belum seluruhnya executable |
| Unit | `UT-{domain}-001` | ID rencana; bukti aktual hanya dari suite yang dijalankan, lihat laporan run |
| Integration | `IT-{domain}-001` | ID rencana; 12 test API integration berjalan lulus, tetapi bukan bukti cakupan seluruh test plan fitur |
| E2E | `E2E-{domain}-001` | 2/2 skenario runtime dilaporkan lulus; belum memetakan semua 20 workflow |
| k6 | `K6-{domain}-001` | rencana; tidak ada business workload script aktif yang dijalankan |
| AI evaluation | `AI-001` dst. | corpus spesifikasi; belum ada scorecard model produksi |

Gunakan [matriks regresi dua peran](TWO-ROLE-REGRESSION-AND-E2E.md) untuk cakupan target `ADMIN`/`USER`, satu bisnis, subscription, admin, dan PM AI. Matriks feature di bawah mempertahankan baseline historis dan menghubungkan setiap FG ke ID test plan lama. Penanggung jawab feature harus memperbarui status serta tautan evidence setelah test nyata tersedia.

- [FG-01](../04-features/FG-01-public-discovery/TEST-PLAN.md) · UT-PUB-001, IT-PUB-001, E2E-PUB-001, K6-PUB-001
- [FG-02](../04-features/FG-02-authentication/TEST-PLAN.md) · UT-AUT-001, IT-AUT-001, E2E-AUT-001, K6-AUT-001
- [FG-03](../04-features/FG-03-onboarding/TEST-PLAN.md) · UT-ONB-001, IT-ONB-001, E2E-ONB-001, K6-ONB-001
- [FG-04](../04-features/FG-04-workspace/TEST-PLAN.md) · baseline workspace retired; cakupan target memakai REG-D1-003 sampai REG-D1-005 dan REG-DB-002
- [FG-05](../04-features/FG-05-command-center/TEST-PLAN.md) · UT-CMD-001, IT-CMD-001, E2E-CMD-001, K6-CMD-001
- [FG-06](../04-features/FG-06-copilot/TEST-PLAN.md) · UT-COP-001, IT-COP-001, E2E-COP-001, K6-COP-001
- [FG-07](../04-features/FG-07-strategy/TEST-PLAN.md) · UT-STR-001, IT-STR-001, E2E-STR-001, K6-STR-001
- [FG-08](../04-features/FG-08-market-intelligence/TEST-PLAN.md) · UT-MKT-001, IT-MKT-001, E2E-MKT-001, K6-MKT-001
- [FG-09](../04-features/FG-09-marketing/TEST-PLAN.md) · UT-CAM-001, IT-CAM-001, E2E-CAM-001, K6-CAM-001
- [FG-10](../04-features/FG-10-sales/TEST-PLAN.md) · UT-SAL-001, IT-SAL-001, E2E-SAL-001, K6-SAL-001
- [FG-11](../04-features/FG-11-inbox/TEST-PLAN.md) · UT-INB-001, IT-INB-001, E2E-INB-001, K6-INB-001
- [FG-12](../04-features/FG-12-customers/TEST-PLAN.md) · UT-CUS-001, IT-CUS-001, E2E-CUS-001, K6-CUS-001
- [FG-13](../04-features/FG-13-catalog/TEST-PLAN.md) · UT-PRD-001, IT-PRD-001, E2E-PRD-001, K6-PRD-001
- [FG-14](../04-features/FG-14-inventory/TEST-PLAN.md) · UT-INV-001, IT-INV-001, E2E-INV-001, K6-INV-001
- [FG-15](../04-features/FG-15-procurement/TEST-PLAN.md) · UT-PUR-001, IT-PUR-001, E2E-PUR-001, K6-PUR-001
- [FG-16](../04-features/FG-16-finance/TEST-PLAN.md) · UT-FIN-001, IT-FIN-001, E2E-FIN-001, K6-FIN-001
- [FG-17](../04-features/FG-17-analytics/TEST-PLAN.md) · UT-ANA-001, IT-ANA-001, E2E-ANA-001, K6-ANA-001
- [FG-18](../04-features/FG-18-digital-twin/TEST-PLAN.md) · UT-TWN-001, IT-TWN-001, E2E-TWN-001, K6-TWN-001
- [FG-19](../04-features/FG-19-sandbox/TEST-PLAN.md) · UT-SIM-001, IT-SIM-001, E2E-SIM-001, K6-SIM-001
- [FG-20](../04-features/FG-20-proactive-intelligence/TEST-PLAN.md) · UT-SIG-001, IT-SIG-001, E2E-SIG-001, K6-SIG-001
- [FG-21](../04-features/FG-21-action-center/TEST-PLAN.md) · UT-ACT-001, IT-ACT-001, E2E-ACT-001, K6-ACT-001
- [FG-22](../04-features/FG-22-approval/TEST-PLAN.md) · UT-APR-001, IT-APR-001, E2E-APR-001, K6-APR-001
- [FG-23](../04-features/FG-23-execution/TEST-PLAN.md) · UT-EXE-001, IT-EXE-001, E2E-EXE-001, K6-EXE-001
- [FG-24](../04-features/FG-24-outcome/TEST-PLAN.md) · UT-OUT-001, IT-OUT-001, E2E-OUT-001, K6-OUT-001
- [FG-25](../04-features/FG-25-multimodal/TEST-PLAN.md) · UT-MED-001, IT-MED-001, E2E-MED-001, K6-MED-001
- [FG-26](../04-features/FG-26-knowledge/TEST-PLAN.md) · UT-KNO-001, IT-KNO-001, E2E-KNO-001, K6-KNO-001
- [FG-27](../04-features/FG-27-knowledge-graph/TEST-PLAN.md) · UT-KGR-001, IT-KGR-001, E2E-KGR-001, K6-KGR-001
- [FG-28](../04-features/FG-28-memory/TEST-PLAN.md) · UT-MEM-001, IT-MEM-001, E2E-MEM-001, K6-MEM-001
- [FG-29](../04-features/FG-29-personalization/TEST-PLAN.md) · UT-PER-001, IT-PER-001, E2E-PER-001, K6-PER-001
- [FG-30](../04-features/FG-30-learning/TEST-PLAN.md) · UT-LRN-001, IT-LRN-001, E2E-LRN-001, K6-LRN-001
- [FG-31](../04-features/FG-31-integrations/TEST-PLAN.md) · UT-INT-001, IT-INT-001, E2E-INT-001, K6-INT-001
- [FG-32](../04-features/FG-32-import-sync/TEST-PLAN.md) · UT-SYN-001, IT-SYN-001, E2E-SYN-001, K6-SYN-001
- [FG-33](../04-features/FG-33-team/TEST-PLAN.md) · baseline team retired; regression aktif membuktikan undangan, membership, dan role assignment tidak tersedia
- [FG-34](../04-features/FG-34-automation-policy/TEST-PLAN.md) · UT-POL-001, IT-POL-001, E2E-POL-001, K6-POL-001
- [FG-35](../04-features/FG-35-notifications/TEST-PLAN.md) · UT-NTF-001, IT-NTF-001, E2E-NTF-001, K6-NTF-001
- [FG-36](../04-features/FG-36-settings-security/TEST-PLAN.md) · UT-SEC-001, IT-SEC-001, E2E-SEC-001, K6-SEC-001
- [FG-37](../04-features/FG-37-billing/TEST-PLAN.md) · UT-BIL-001, IT-BIL-001, E2E-BIL-001, K6-BIL-001
- [FG-38](../04-features/FG-38-support/TEST-PLAN.md) · UT-SUP-001, IT-SUP-001, E2E-SUP-001, K6-SUP-001
- [FG-39](../04-features/FG-39-administration/TEST-PLAN.md) · UT-ADM-001, IT-ADM-001, E2E-ADM-001, K6-ADM-001

[Daftar bagian](README.md)
