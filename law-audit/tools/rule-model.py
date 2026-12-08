"""Finite semantic rule checker; facts and priority relationships are explicit inputs.
Unknown facts are evaluated over all completions, not silently assigned false.
This is a reference model for hand-transcribed rules, not legal-language parsing.
"""
from dataclasses import dataclass
from itertools import product

@dataclass(frozen=True)
class Rule:
    id: str
    source: str
    when: tuple             # conjunction of (fact, required truth)
    subject: str            # exclusive outcome slot; independent effects require separate slots
    effect: str
    priority: int = 0       # explicit priority within same subject; not inferred from source order

def evaluate(rules, facts):
    if len({r.id for r in rules}) != len(rules):
        raise ValueError("duplicate rule id")
    if any(type(v) is not bool for v in facts.values()):
        raise ValueError("facts must be booleans")
    missing = sorted({k for r in rules for k, _ in r.when} - facts.keys())
    if len(missing) > 16:
        raise ValueError("too many unknown facts for exhaustive finite model")
    subjects = sorted({r.subject for r in rules})
    outcomes = {s:set() for s in subjects}
    for values in product((False, True), repeat=len(missing)):
        world = facts | dict(zip(missing, values))
        active = [r for r in rules if all(world[k] == v for k,v in r.when)]
        for subject in subjects:
            candidates = [r for r in active if r.subject == subject]
            if not candidates:
                outcomes[subject].add(())
                continue
            highest = max(r.priority for r in candidates)
            effects = tuple(sorted({r.effect for r in candidates if r.priority == highest}))
            outcomes[subject].add(effects)
    return {s: {"possible": sorted(o), "certain":len(o)==1,
                "conflict_possible":any(len(e)>1 for e in o)}
            for s,o in outcomes.items()}

# Distinct alternative responsible parties, Art.717(1); additional grounds outside model.
WORKS = (
    Rule("717-main", "民法717条1項本文", (("defect_cause",True),), "responsible_party_717_1","occupier"),
    Rule("717-exception", "民法717条1項ただし書", (("defect_cause",True),("necessary_care",True)), "responsible_party_717_1","owner",1),
)
# Specific cancellation ground only; exception priorities follow art.5(1) and (3).
MINOR = (
    Rule("5-main", "民法5条1・2項", (("minor",True),("legal_act",True),("consent",False)), "cancellation_ground_5","present"),
    Rule("5-benefit", "民法5条1項ただし書", (("minor",True),("legal_act",True),("merely_benefit",True)), "cancellation_ground_5","excluded",1),
    Rule("5-property", "民法5条3項", (("minor",True),("legal_act",True),("permitted_property",True)), "cancellation_ground_5","excluded",1),
)
