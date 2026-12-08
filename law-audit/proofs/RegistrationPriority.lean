import Std
-- Abstract models only: P = positive requirements are fulfilled, N = a disqualification exists.
def rawDuty (p : Bool) : Bool := p
def rawBan (n : Bool) : Bool := n
def qualifiedDuty (p n : Bool) : Bool := p && !n
theorem rawOverlap : rawDuty true = true ∧ rawBan true = true := by decide
theorem priorityConsistent (p n : Bool) : !(qualifiedDuty p n && rawBan n) = true := by cases p <;> cases n <;> decide
theorem noDisqualificationPreservesDuty (p : Bool) : qualifiedDuty p false = rawDuty p := by cases p <;> decide
