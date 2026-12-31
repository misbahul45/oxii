Feature: Provisioning dan resolusi bisnis tunggal

  @BDD-BIZ-001 @UF-BIZ-001 @FG-04 @R1 @P0
  Scenario: Provisioning dan resolusi bisnis tunggal
    Given konteks USER dan data uji terisolasi
    When sistem memproses permintaan business
    Then Dua registrasi serentak menghasilkan satu bisnis, akses silang ditolak
