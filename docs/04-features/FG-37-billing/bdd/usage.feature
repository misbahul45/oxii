Feature: Reservasi dan pencatatan kuota

  @BDD-MTR-001 @UF-MTR-001 @FG-37 @R1 @P0
  Scenario: Reservasi dan pencatatan kuota
    Given konteks USER dan data uji terisolasi
    When sistem memproses permintaan usage
    Then Permintaan serentak tidak melampaui batas dan retry dihitung sekali
