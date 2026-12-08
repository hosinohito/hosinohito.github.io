import Std
def satAll (xs : List Bool) : Bool := xs.all id
def satAny (xs : List Bool) : Bool := xs.any id

-- A child condition may contain an additional predicate independent of its nested list.
def childCond (guard : Bool) (xs : List Bool) (allMode : Bool) : Bool :=
  guard && (if allMode then satAll xs else satAny xs)

theorem allAppend (xs ys : List Bool) :
    satAll (xs ++ ys) = (satAll xs && satAll ys) := by
  simp [satAll, List.all_append]

theorem anyAppend (xs ys : List Bool) :
    satAny (xs ++ ys) = (satAny xs || satAny ys) := by
  simp [satAny, List.any_append]

theorem guardRequired (xs : List Bool) (mode : Bool) :
    childCond false xs mode = false := by
  simp [childCond]

-- Different nesting choices are not interchangeable.
theorem anyOfAllDiffersFromAllOfAny :
    satAny [satAll [true,false], satAll [false,true]]
    != satAll [satAny [true,false], satAny [false,true]] := by decide

theorem guardCannotBeDiscarded :
    childCond false [true,true] true != satAll [true,true] := by decide
