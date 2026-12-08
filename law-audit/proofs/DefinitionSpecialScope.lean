def resolveDefinition (general specific : Nat) (inside excepted : Bool) : Nat :=
  if inside && !excepted then specific else general
theorem local_precedence (g l : Nat) :
    resolveDefinition g l true false = l := by rfl
theorem excluded_uses_global (g l : Nat) :
    resolveDefinition g l true true = g := by rfl
theorem outside_uses_global (g l : Nat) :
    resolveDefinition g l false false = g := by rfl
