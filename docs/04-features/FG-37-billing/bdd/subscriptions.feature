Feature: Terapkan siklus langganan

  @BDD-SUB-001 @UF-SUB-001 @FG-37 @R1 @P0
  Scenario: Terapkan siklus langganan
    Given konteks USER dan data uji terisolasi
    When sistem memproses permintaan subscriptions
    Then Periode aktif tidak bertumpuk dan perubahan paket berlaku pada waktu efektif
