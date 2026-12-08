import Lean
def pension_acquisition_I (v_age0 : Bool) (v_home0 : Bool) (v_clear0 : Bool) (v_age1 : Bool) (v_home1 : Bool) (v_clear1 : Bool) : Bool := ((v_age1 && v_home1 && v_clear1) && ((!v_age0 && v_age1) || (!v_home0 && v_home1) || (!v_clear0 && v_clear1)))
def pension_month_due (v_start : Nat) (v_end : Nat) (v_stopStart : Nat) (v_stopEnd : Nat) (v_month : Nat) : Bool := (((decide (v_start < v_month)) && (decide (v_month ≤ v_end))) && (!((decide (v_stopStart < v_month)) && (decide (v_month ≤ v_stopEnd)))))
def pension_application_permission (v_applicant : Bool) (v_headExists : Bool) (v_headQual : Bool) (v_spouseExists : Bool) (v_spouseQual : Bool) (v_excluded : Bool) (v_application : Bool) : Bool := (v_application && v_applicant && ((!v_headExists) || v_headQual) && ((!v_spouseExists) || v_spouseQual) && (!v_excluded))
theorem acquisition_matches_transition (a b c d e f : Bool) : pension_acquisition_I a b c d e f = (!(a && b && c) && d && e && f) := by cases a <;> cases b <;> cases c <;> cases d <;> cases e <;> cases f <;> decide
theorem no_payment_during_stop (s e a b m : Nat) : pension_month_due s e a b m = true → ¬ (a < m ∧ m ≤ b) := by intro h hstop; simp [pension_month_due, hstop.1, hstop.2] at h
theorem application_needs_requested (a he h se s e : Bool) : pension_application_permission a he h se s e false = false := by simp [pension_application_permission]
