import Std
def siblings : List (Nat × Nat) := [(1,1921450),(2,31),(3,5),(4,6),(6,4),(9,2),(26,1),(50,1)]
theorem siblings_occurrences : (siblings.map (fun p => p.1*p.2)).sum = 1921669 := by decide
theorem siblings_duplicates : (siblings.filter (fun p => p.1 > 1) |>.map Prod.snd).sum = 50 := by decide
theorem siblings_extra : (siblings.map (fun p => (p.1-1)*p.2)).sum = 169 := by decide
def articles : List (Nat × Nat) := [(1,383841)]
theorem articles_occurrences : (articles.map (fun p => p.1*p.2)).sum = 383841 := by decide
theorem articles_duplicates : (articles.filter (fun p => p.1 > 1) |>.map Prod.snd).sum = 0 := by decide
theorem articles_extra : (articles.map (fun p => (p.1-1)*p.2)).sum = 0 := by decide
