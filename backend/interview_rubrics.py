"""Interview prompts with explicit reference concepts for local feedback."""
import re

RUBRICS = [
    ("Retrieval-Augmented Generation", "How would you check whether a retrieval assistant cites the right passage?",
     {"labelled queries": ["label", "ground truth"], "retrieval measure": ["recall", "precision", "ranking"],
      "answer grounding": ["citation", "ground", "source"]}, "What would you inspect first if retrieval succeeds but the answer is wrong?"),
    ("LangGraph", "How would you resume an interrupted agent workflow without repeating an external action?",
     {"durable state": ["checkpoint", "persist"], "safe retry": ["idempot", "deduplic"],
      "control flow": ["transition", "routing", "edge"]}, "How would you test a failure immediately after a tool returns?"),
    ("SQL", "Two requests try to reserve the last seat. How would you prevent a double booking?",
     {"atomic change": ["transaction", "atomic"], "concurrency control": ["lock", "isolation", "constraint", "conditional update"],
      "conflict handling": ["retry", "conflict", "rollback"]}, "How would you reproduce both requests in an integration test?"),
    ("Testing", "How would you test a service that sometimes receives a timeout from its dependency?",
     {"controlled dependency": ["fake", "stub", "mock"], "failure case": ["timeout", "exception"],
      "observable behavior": ["assert", "verify", "expect"]}, "What should the caller see after the final retry?"),
    ("React", "Why can an older search result overwrite a newer result in a React UI?",
     {"concurrent requests": ["race", "out of order", "asynchronous"], "stale response guard": ["abort", "cancel", "request id", "ignore"],
      "regression check": ["test", "simulate"]}, "How would your test force the older response to arrive last?"),
    ("Machine Learning", "How would you evaluate a classifier when one class is rare?",
     {"representative split": ["stratif", "held-out", "holdout"], "minority class metrics": ["recall", "precision", "f1"],
      "baseline": ["baseline", "majority"]}, "What changes if a missed positive costs much more than a false alarm?"),
]


def for_role(pack):
    skills = set(pack["required"] + pack["preferred"])
    if skills.intersection({"Model Training", "Model Evaluation"}):
        skills.add("Machine Learning")
    return [rubric for rubric in RUBRICS if rubric[0] in skills]


def feedback(question, answer, pack):
    for skill, prompt, concepts, followup in for_role(pack):
        if prompt == question:
            clauses = re.split(r"[.;!?]|\bbut\b", answer.casefold())
            def discusses(term):
                for clause in clauses:
                    for hit in re.finditer(r"\b" + re.escape(term), clause):
                        before = clause[:hit.start()]
                        if not re.search(r"\b(?:no|not|never|without|avoid)\b(?:\W+\w+){0,3}\W*$", before):
                            return True
                return False
            present = [concept for concept, terms in concepts.items() if any(discusses(t) for t in terms)]
            return {"skill": skill, "mentioned": present, "review": [c for c in concepts if c not in present],
                    "followup": followup}
    return None
