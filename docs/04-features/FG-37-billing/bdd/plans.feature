Feature: Kelola paket dan hak fitur

  @BDD-PLN-001 @UF-PLN-001 @FG-37 @R1 @P0
  Scenario: Kelola paket dan hak fitur
    Given konteks ADMIN dan data uji terisolasi
    When sistem memproses permintaan plans
    Then Versi harga lama tetap dapat diaudit dan paket tidak mengubah peran
