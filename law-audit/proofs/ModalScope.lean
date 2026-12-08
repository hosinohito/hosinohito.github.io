import Std
namespace ModalScope
inductive Act
 | changeContribution | suspendContribution
 deriving DecidableEq
-- A shared verb does not make the acts identical.
theorem distinctObjects : Act.changeContribution ≠ Act.suspendContribution := by decide
inductive Procedure
 | ordinary | summaryCourt
 deriving DecidableEq
-- A general rule and an explicit special rule are not simultaneously applicable.
def writingRequired (p : Procedure) : Bool :=
 match p with
 | .ordinary => true
 | .summaryCourt => false
theorem ordinaryRule : writingRequired .ordinary = true := by decide
theorem specialRule : writingRequired .summaryCourt = false := by decide
-- Art.276(2) requires written preparation OR direct notice in its condition.
def requiredAlternative (needsAdvance : Bool) : Bool := needsAdvance
def compliance (needsAdvance written notified : Bool) : Bool :=
 !requiredAlternative needsAdvance || written || notified
theorem noticeSufficesForAlternative (needs : Bool) :
 compliance needs false true = true := by cases needs <;> decide
theorem noEitherWhenRequired : compliance true false false = false := by decide
end ModalScope
