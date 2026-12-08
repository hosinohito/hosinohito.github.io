def obligation (active action : Bool) : Bool := !active || action
theorem alternative_is_enough (active a b c : Bool) :
    active = true → a = true → obligation active (a || b || c) = true := by
  cases active <;> cases a <;> cases b <;> cases c <;> decide
theorem alternatives_not_cumulative :
    obligation true (true || false || false) = true ∧
    obligation true (true && false && false) = false := by decide
theorem all_condition_required (a b action : Bool) :
    a = false → obligation (a && b) action = true := by
  cases a <;> cases b <;> cases action <;> decide
theorem all_false_violates (active : Bool) :
    active = true → obligation active (false || false || false) = false := by
  cases active <;> decide
