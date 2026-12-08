def formula (ground statement known later : Bool) : Nat :=
  if statement && known && !later then 2 else if ground then 1 else 0

def rulePriority (ground statement known later : Bool) : Nat :=
  if statement && (!known || later) then (if ground then 1 else 0)
  else if statement then 2
  else if ground then 1 else 0

theorem recusal_equivalent (g s k l : Bool) :
    formula g s k l = rulePriority g s k l := by
  cases g <;> cases s <;> cases k <;> cases l <;> decide

theorem exception_not_new_ground (g s k l : Bool) :
    g = false → formula g s k l ≠ 1 := by
  cases g <;> cases s <;> cases k <;> cases l <;> decide

theorem no_competing_effects (g s k l : Bool) :
    ¬ (formula g s k l = 1 ∧ formula g s k l = 2) := by
  cases g <;> cases s <;> cases k <;> cases l <;> decide
