import Std
namespace RuleUncertainty
inductive Result where
 | noRule | occupier | owner
 deriving DecidableEq
def resolve (trigger care : Bool) : Result :=
 if !trigger then .noRule else if care then .owner else .occupier
def possible (trigger : Bool) (care : Option Bool) : List Result :=
 match care with
 | some c => [resolve trigger c]
 | none => [resolve trigger false, resolve trigger true]
theorem unknownIncludesBoth (c : Bool) :
 resolve true c ∈ possible true none := by cases c <;> decide
theorem noTriggerIndependent (c : Bool) :
 resolve false c = .noRule := by cases c <;> decide
theorem unknownCareNotCertain :
 resolve true false ≠ resolve true true := by decide
theorem refinement (trigger c : Bool) :
 resolve trigger c ∈ possible trigger none := by cases trigger <;> cases c <;> decide
end RuleUncertainty
