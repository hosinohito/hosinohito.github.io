def nearestUnit (numerator denominator unit : Nat) : Nat :=
  ((2*numerator+denominator*unit)/(2*denominator*unit))*unit
theorem official_example_rounding :
    nearestUnit (847300*455) 480 1 = 803170 := by native_decide
theorem simplified_rounding_differs :
    nearestUnit (847300*455) 480 100 = 803200 := by native_decide
theorem two_rounding_stages_not_equal :
    nearestUnit ((nearestUnit 780857 1 100)*125) 480 1 ≠
    nearestUnit (780857*125) 480 100 := by native_decide
