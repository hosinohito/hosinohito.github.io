def qual (a b c : Bool) := a && b && c
def rise (x y : Bool) := !x && y
def anyRise (a b c a' b' c' : Bool) :=
  rise a a' || rise b b' || rise c c'
theorem guarded_acquisition (a b c a' b' c' : Bool) :
    (qual a' b' c' && anyRise a b c a' b' c') =
    (!qual a b c && qual a' b' c') := by
  cases a <;> cases b <;> cases c <;> cases a' <;> cases b' <;> cases c' <;> decide
theorem unguarded_counterexample :
    anyRise false false true true false true = true ∧
    qual true false true = false := by decide
def inMonthRange (a b m : Nat) : Bool := decide (a < m ∧ m ≤ b)
theorem same_month_no_stop (a m : Nat) : inMonthRange a a m = false := by
  simp [inMonthRange, Nat.not_lt_of_ge]
theorem pay_not_suspended (s e a b m : Nat) :
    (inMonthRange s e m && !inMonthRange a b m) = true →
    inMonthRange a b m = false := by
  cases h : inMonthRange a b m <;> simp [h]
def eligible (a he h se s excluded : Bool) :=
  a && (!he || h) && (!se || s) && !excluded
def blocked (a he h se s excluded : Bool) :=
  !a || (he && !h) || (se && !s) || excluded
theorem application_gate (a he h se s e : Bool) :
    eligible a he h se s e = !blocked a he h se s e := by
  cases a <;> cases he <;> cases h <;> cases se <;> cases s <;> cases e <;> decide
theorem decision_distinct (app qual decision : Bool) :
    (app && qual && decision) = true → app = true := by
  cases app <;> cases qual <;> cases decision <;> decide
