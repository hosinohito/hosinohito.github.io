import Std
/- Formal abstraction of Civil Code Art. 176–178 and 717(1).
   The predicates are assumed inputs; not legal fact-finding or total legal interpretation. -/
namespace CivilEffects
inductive AssetKind
 | immovable | movable
 deriving DecidableEq
structure TransferFacts where
  agreement : Bool
  kind : AssetKind
  registered : Bool
  delivered : Bool
def effective (f : TransferFacts) : Bool := f.agreement
-- Art. 177/178 specify necessary prerequisites; their presence is not a general proof of opposability.
def prerequisite (f : TransferFacts) : Bool :=
 match f.kind with
 | .immovable => f.registered
 | .movable => f.delivered
def notOpposableByThisRule (f : TransferFacts) : Bool := !prerequisite f
theorem effective_without_registration :
  effective ⟨true,.immovable,false,false⟩ = true ∧
  notOpposableByThisRule ⟨true,.immovable,false,false⟩ = true := by decide
theorem delivery_not_registration :
  prerequisite ⟨true,.movable,false,true⟩ = true := by decide
theorem registration_not_delivery :
  prerequisite ⟨true,.immovable,true,false⟩ = true := by decide
theorem immovable_missing_registration (a d : Bool) :
  notOpposableByThisRule ⟨a,.immovable,false,d⟩ = true := by cases a <;> cases d <;> decide
theorem movable_missing_delivery (a r : Bool) :
  notOpposableByThisRule ⟨a,.movable,r,false⟩ = true := by cases a <;> cases r <;> decide

-- 717(1): main rule and explicitly overriding proviso.
inductive Party
 | occupier | owner
 deriving DecidableEq
structure WorkFacts where
  defectCausedHarm : Bool
  occupierNecessaryCare : Bool
def assignedBy717 (f : WorkFacts) : Option Party :=
 if !f.defectCausedHarm then none
 else if f.occupierNecessaryCare then some .owner else some .occupier
theorem rule_and_proviso_exclusive (f : WorkFacts) :
  ¬ (assignedBy717 f = some .owner ∧ assignedBy717 f = some .occupier) := by
  intro h; have h' := h.1.symm.trans h.2; cases h'
theorem main_rule : assignedBy717 ⟨true,false⟩ = some .occupier := by decide
theorem proviso_priority : assignedBy717 ⟨true,true⟩ = some .owner := by decide
theorem no_trigger (care : Bool) : assignedBy717 ⟨false,care⟩ = none := by cases care <;> decide
end CivilEffects
