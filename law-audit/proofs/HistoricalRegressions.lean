-- Small finite witnesses extracted from historical e-Gov versions.
-- Identity is established externally by exact matching of provision bodies.
namespace HistoricalRegressions
inductive RuleBody | displayDuty | other deriving DecidableEq
def before : Nat → RuleBody := fun p => if p == 6 then .displayDuty else .other
def after2018 : Nat → RuleBody := fun p => if p == 7 then .displayDuty else .other
def stillNamesDuty (version : Nat → RuleBody) (target : Nat) : Bool :=
  decide (version target = .displayDuty)
theorem originalValid : stillNamesDuty before 6 = true := by decide
theorem staleReferenceDetected : stillNamesDuty after2018 6 = false := by decide
theorem corrected2021 : stillNamesDuty after2018 7 = true := by decide
-- The JAS lexical match is checked against the extracted canonical declared term.
def definedTerms : List String := ["指定農林物資"]
theorem historicalVariantUndefined : definedTerms.contains "指定農林物質" = false := by decide
theorem correctedTermDefined : definedTerms.contains "指定農林物資" = true := by decide
end HistoricalRegressions
