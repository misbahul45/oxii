Feature: Verifikasi checkout dan faktur

  @BDD-PAY-001 @UF-PAY-001 @FG-37 @R1 @P0
  Scenario: Verifikasi checkout dan faktur
    Given konteks USER dan data uji terisolasi
    When sistem memproses permintaan payments
    Then Callback sah ganda atau terlambat tidak menggandakan pembayaran
