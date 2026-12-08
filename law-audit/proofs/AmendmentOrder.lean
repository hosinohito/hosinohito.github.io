-- Abstract title gate for two amendments and strictly earlier adjustment.
def titleAtB (aEarlier : Bool) : Bool := aEarlier
def expectedAtB (aEarlier adjusted : Bool) : Bool := aEarlier && adjusted
def accepts (aEarlier adjusted : Bool) : Bool :=
  titleAtB aEarlier == expectedAtB aEarlier adjusted
theorem adjusted_both_orders (aEarlier : Bool) : accepts aEarlier true = true := by
  cases aEarlier <;> decide
theorem unadjusted_A_first : accepts true false = false := by decide
theorem unadjusted_B_first : accepts false false = true := by decide
