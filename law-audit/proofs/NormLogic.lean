-- The semantic predicates are inputs, not inferred from legal language by Lean.
def applies (condition exception : Bool) : Bool := condition && !exception
def satisfies (duty prohibition action : Bool) : Bool :=
  (!duty || action) && (!prohibition || !action)
theorem conflict (action : Bool) : satisfies true true action = false := by
  cases action <;> decide
theorem mutuallyExclusive (a : Bool) :
    ¬ (applies a false = true ∧ applies (!a) false = true) := by
  cases a <;> decide
theorem exceptionDisables (c : Bool) : applies c true = false := by
  cases c <;> decide
