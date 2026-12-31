Feature: Navigasi ADMIN dan pengelolaan akun

  @BDD-ACC-001 @UF-ACC-001 @FG-39 @R1 @P0
  Scenario: Navigasi ADMIN dan pengelolaan akun
    Given konteks ADMIN dan data uji terisolasi
    When sistem memproses permintaan accounts
    Then Suspensi mencabut sesi dan pemulihan tercatat tanpa akses isi bisnis
