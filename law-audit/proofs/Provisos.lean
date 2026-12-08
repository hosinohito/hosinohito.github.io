-- Generic Boolean semantics of an explicit exclusion; predicate interpretation is external.
def applicable (main exception : Bool) : Bool := main && !exception
theorem exception_precedence (main : Bool) : applicable main true = false := by cases main <;> decide
theorem no_exception (main : Bool) : applicable main false = main := by cases main <;> decide
theorem no_main (exception : Bool) : applicable false exception = false := by cases exception <;> decide
