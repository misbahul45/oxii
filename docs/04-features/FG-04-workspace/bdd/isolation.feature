Feature: Migrasi kepemilikan dan RLS

  @BDD-ISO-001 @UF-ISO-001 @FG-04 @R1 @P0
  Scenario: Migrasi kepemilikan dan RLS
    Given konteks USER dan data uji terisolasi
    When sistem memproses permintaan isolation
    Then Konflik multi-bisnis masuk karantina, transaksi lama utuh dan RLS menolak akun kedua
