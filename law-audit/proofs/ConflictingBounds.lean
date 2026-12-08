-- Same-dimension lower bounds are compatible (mathematical statement only).
theorem lowerBoundsCompatible (a b : Nat) :
    ∃ x : Nat, a ≤ x ∧ b ≤ x := by
  exact ⟨max a b, Nat.le_max_left a b, Nat.le_max_right a b⟩
theorem doorWidth : ∃ x : Nat, 800 ≤ x ∧ 900 ≤ x := by
  exact lowerBoundsCompatible 800 900
theorem lobbyWidth : ∃ x : Nat, 1500 ≤ x ∧ 1800 ≤ x := by
  exact lowerBoundsCompatible 1500 1800
theorem cabinWidth : ∃ x : Nat, 1400 ≤ x ∧ 1600 ≤ x := by
  exact lowerBoundsCompatible 1400 1600
