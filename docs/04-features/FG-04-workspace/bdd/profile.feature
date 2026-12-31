Feature: Bisnis Saya dan navigasi USER

  @BDD-PRF-001 @UF-PRF-001 @FG-04 @R1 @P0
  Scenario: Bisnis Saya dan navigasi USER
    Given konteks USER dan data uji terisolasi
    When sistem memproses permintaan profile
    Then Profil tersimpan tanpa pemilih slug, undangan dan rute ganti bisnis ditutup
