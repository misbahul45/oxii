Feature: Registrasi USER dan migrasi peran

  @BDD-IDN-001 @UF-IDN-001 @FG-02 @R1 @P0
  Scenario: Registrasi USER dan migrasi peran
    Given konteks USER dan data uji terisolasi
    When sistem memproses permintaan identity
    Then ADMIN hanya melalui provisioning internal, anggota lama tanpa kepemilikan dikarantina
