def releaseStep (a b chooseA : Bool) : Bool × Bool :=
  if chooseA then (a || !b, b) else (a, b || !a)
theorem exclusive_release_step (a b k : Bool) :
    ¬ (a = true ∧ b = true) →
    ¬ ((releaseStep a b k).1 = true ∧ (releaseStep a b k).2 = true) := by
  cases a <;> cases b <;> cases k <;> decide
def applicationAsRelease (a b : Bool) : Bool × Bool := (a,b)
theorem naive_dual_application :
    (applicationAsRelease true true).1 = true ∧ (applicationAsRelease true true).2 = true := by decide
