Feature: Koreksi langganan dan audit administratif

  @BDD-ADJ-001 @UF-ADJ-001 @FG-39 @R1 @P0
  Scenario: Koreksi langganan dan audit administratif
    Given konteks ADMIN dan data uji terisolasi
    When sistem memproses permintaan adjustments
    Then Perubahan menyimpan alasan, nilai sebelum dan sesudah serta pelaku
