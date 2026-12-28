# INTEGRATION-CHECKPOINTS

| Checkpoint | Dependency atau contract yang diperiksa | Bukti untuk lanjut |
|---|---|---|
| Aktivasi akun | Auth→workspace hard; workspace→onboarding hard | User, tenant, role dan workspace diikat; authorization negatif tenant lulus; ulangi request tidak menggandakan aktivasi. |
| Catalog ke stock | Catalog→inventory hard | SKU tenant unik; saldo non-negatif; dua koneksi menguji unit terakhir; reservation and release idempotent. |
| Order ke analytics | Customer/catalog hard; inventory receipt, fulfilled order ledger, finance ledger contracts | Order receipt punya version/tenant; finance amount exact; aggregate dapat direproduksi dari records. |
| Knowledge ke Copilot | Knowledge→Copilot hard | Retrieval evidence menunjuk document version, tenant, policy dan citations. |
| Approval ke execution | Policy/team→approval, approval→execution hard | Decision terikat actor, proposal version, policy version, expiry dan idempotency key. |
| Execution ke outcome | Execution→Outcome hard; metric snapshot contract | Effect evidence bisa diverifikasi; metric source version dan periode disepakati. |
| Integration import | Consent/integration dan catalog dependency | Credential stays server-side; checksum/dedupe dan reconciliation menghasilkan satu perubahan; replay aman. |

Hentikan integrasi ketika kontrak atau rekonsiliasi gagal. Jangan mengisi gap dengan fake data. Gunakan fallback contract yang tercatat pada dependency registry.

[Daftar bagian](README.md)
