import Std
namespace DeletedReference
inductive Target
 | active | absent | deleted
 deriving DecidableEq
def existsNumber : Target → Bool
 | .absent => false
 | _ => true
def operative : Target → Bool
 | .active => true
 | _ => false
theorem deletedNumberExists : existsNumber .deleted = true := by decide
theorem deletedNotOperative : operative .deleted = false := by decide
theorem existenceIsInsufficient : ∃ t, existsNumber t = true ∧ operative t = false := by
 exact ⟨.deleted, by decide, by decide⟩
end DeletedReference
