Feature: Regresi orkestrasi dan evaluasi AI

  @BDD-EVL-001 @UF-EVL-001 @FG-06 @R1 @P0
  Scenario: Regresi orkestrasi dan evaluasi AI
    Given konteks USER dan data uji terisolasi
    When sistem memproses permintaan ai-evaluation
    Then Uji isolasi dua akun, batas iterasi, abstensi tanpa sumber dan pencegahan eksekusi mandiri
