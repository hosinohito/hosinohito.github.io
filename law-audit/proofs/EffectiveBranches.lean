import Std
def firstBranch (a b1 : Nat) : Prop := a < b1
def secondBranch (a b1 b2 : Nat) : Prop := a < b2 ∧ ¬ firstBranch a b1
theorem exclusiveBranches (a b1 b2 : Nat) : ¬ (firstBranch a b1 ∧ secondBranch a b1 b2) := by
  intro h
  exact h.2.2 h.1
theorem coverageBeforeLate (a b1 b2 : Nat) (h : a < b2) :
    firstBranch a b1 ∨ secondBranch a b1 b2 := by
  by_cases p : firstBranch a b1
  · exact Or.inl p
  · exact Or.inr ⟨h,p⟩
theorem actualFirst : firstBranch 20121001 20121030 := by unfold firstBranch; decide
theorem actualSecondExcluded : ¬ secondBranch 20121001 20121030 20130130 := by
  intro h
  exact h.2 actualFirst
