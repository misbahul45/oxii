# Kontrak otorisasi

API memeriksa `actor_id`, membership aktif, `tenant_id`, capability, ownership objek, state/version, dan policy sebelum membuka atau mengubah resource. Kegagalan pemeriksaan tidak mengungkapkan data objek.

| Jenis aksi | Pemeriksaan |
|---|---|
| read | role dan scope resource; query tenant-filtered sebelum memuat data |
| create/update | permission, tenant, input invariants, expected version, idempotency |
| proposal | hak mengusulkan, risk class, evidence, policy version |
| approve/reject | approver permission, separation of duties, proposal version/hash, expiry |
| execute | approval masih valid, payload hash cocok, permission/policy masih berlaku, idempotency |
| support | owner-granted scope, alasan, waktu expiry, audit |

Agent output tidak menjadi authorization evidence. Tool service memakai actor context yang diterbitkan server dan mengulangi permission/policy check saat call.

[Security matrix](../12-security/ACCESS-CONTROL.md)

[Daftar bagian](README.md)
