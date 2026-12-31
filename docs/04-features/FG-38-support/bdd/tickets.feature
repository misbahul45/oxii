Feature: Balas tiket USER sebagai ADMIN

  @BDD-TKT-001 @UF-TKT-001 @FG-38 @R1 @P0
  Scenario: Balas tiket USER sebagai ADMIN
    Given konteks ADMIN dan data uji terisolasi
    When sistem memproses permintaan tickets
    Then Hanya pembuka tiket dapat membaca balasan dan lampiran telah disaring
