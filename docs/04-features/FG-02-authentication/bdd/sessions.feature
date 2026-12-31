Feature: Migrasi sesi dan seed dua akun

  @BDD-SES-001 @UF-SES-001 @FG-02 @R1 @P0
  Scenario: Migrasi sesi dan seed dua akun
    Given konteks USER dan data uji terisolasi
    When sistem memproses permintaan sessions
    Then Token lama ditolak dan seed berulang tidak membuat bisnis tambahan
