def required (p : Bool) := p
def forbidden (p : Bool) := !p
theorem complementary_no_overlap (p : Bool) :
    ¬ (required p = true ∧ forbidden p = true) := by
  cases p <;> decide
theorem complementary_complete (p : Bool) :
    required p = true ∨ forbidden p = true := by
  cases p <;> decide
-- Union of alternative conditions must be negated as a whole.
theorem union_exclusion (a b : Bool) :
    forbidden (a || b) = (!a && !b) := by
  cases a <;> cases b <;> decide
