"""Offline preparation decisions for one reviewed snapshot. No writes or provider calls."""
import datetime as dt
import json
from graphlib import TopologicalSorter
from itertools import chain
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from . import catalog, evidence, match

PRACTICE_TOPICS = {catalog.canonical(q["topic"]) for q in catalog.questions()
                   if q["section"] in ("technical", "coding")}
NAMES = {value: name for name, value in catalog.SKILL_IDS.items()}
DEPENDENCIES = json.loads((catalog.DATA / "preparation_dependencies.json").read_text())
EXACT_LIMIT = 8
BEAM_WIDTH = 10
EFFORT = {"associated": (1, 2), "listed": (2, 4), "verify": (2, 5), "academic": (3, 7),
          "missing": (6, 14), "demonstrated": (0, 0)}
CATEGORIES = {"associated": "Evidence clarification", "listed": "Practical verification",
              "verify": "Practical verification", "academic": "Academic to practical",
              "demonstrated": "Demonstrated"}
EXERCISES = {
    "SQL": "Run a join and an aggregate query on sample data. Explain the schema and check the results.",
    "Java": "Trace one class you implemented and test a collection or exception-handling case.",
    "OOP": "Implement an interface and two classes. Test their behavior through the interface.",
    "Data Structures": "Implement a stack or queue and test empty and repeated inputs.",
    "Algorithms": "Solve a search problem, check edge cases and explain its time complexity.",
    "Git": "Create a branch, commit a change and resolve a merge conflict in a practice repository.",
    "JUnit": "Write a passing case and a failure case for a Java method and run the JUnit suite.",
    "Docker": "Build an image from a Dockerfile and reproduce a local run from a clean checkout.",
    "Model Evaluation": "Evaluate a held-out dataset and explain a metric and an error case.",
}


class Preferences(BaseModel):
    days: int = Field(14, ge=0, le=730)
    hours: float = Field(10, ge=0, le=168, allow_inf_nan=False)
    period: Literal["week", "day"] = "week"
    deadline: dt.date | None = None
    utc_offset: int = Field(0, ge=-720, le=840)
    mode: Literal["mixed", "practice", "project"] = "mixed"
    confidence: Literal["unsure", "comfortable", "new"] = "unsure"
    include_optional: bool = True
    effort: dict[str, Annotated[int, Field(ge=1, le=168)]] = Field(default_factory=dict, max_length=100)
    from_role: str | None = Field(None, max_length=100)
    to_role: str | None = Field(None, max_length=100)


def budget(p, now=None):
    if p.period == "day" and p.hours > 24:
        raise ValueError("Daily study time cannot exceed 24 hours.")
    days = p.days
    if p.deadline:
        today = (now or dt.datetime.now(dt.timezone.utc)).astimezone(
            dt.timezone(dt.timedelta(minutes=p.utc_offset))).date()
        if p.deadline < today:
            raise ValueError("Choose today or a future deadline.")
        days = min(days, (p.deadline - today).days + 1)
    return int(days * p.hours / (7 if p.period == "week" else 1))


def validate_graph(graph):
    sorter = TopologicalSorter()
    for skill, kinds in graph.items():
        if skill not in NAMES or set(kinds) - {"strict", "recommended", "helpful"}:
            raise ValueError("Unknown dependency node or relationship")
        seen = set()
        for kind, groups in kinds.items():
            for group in groups:
                if not group or any(n == skill or n not in NAMES or n in seen for n in group) or len(set(group)) != len(group):
                    raise ValueError("Unknown, duplicated or self-referential dependency")
                seen.update(group)
                if kind == "strict":
                    sorter.add(skill, *group)
    tuple(sorter.static_order())


validate_graph(DEPENDENCIES["skills"])


def links(skill, kind):
    return [[NAMES[n] for n in group] for group in DEPENDENCIES["skills"].get(
        catalog.SKILL_IDS.get(skill), {}).get(kind, [])]


def estimate(state, p, skill, effort_range=None):
    low, high = effort_range or EFFORT[state]
    default = low if p.confidence == "comfortable" else high if p.confidence == "new" else (low + high + 1) // 2
    return p.effort.get(skill, default) if state != "demonstrated" else 0


def project_extension(skill, sources):
    anchors = {skill, *chain.from_iterable(links(skill, "helpful") + links(skill, "strict"))}
    best, title, excerpt, matched = 0, None, "", []
    for block, lines in sources:
        if not block["title"]:
            continue
        for line, terms in lines:
            if line == block["title"]:
                continue
            hits = anchors.intersection(terms)
            if not hits:
                continue
            strength = 2 * int(skill in hits) + len(hits) + int(evidence.concrete(line))
            if strength > best:
                best, title, excerpt, matched = strength, block["title"], line, sorted(hits)
    task = EXERCISES.get(skill, f"Implement one reproducible use of {skill} and test a success case and a failure case.")
    return {"project": title, "excerpt": excerpt, "anchors": matched, "task": task,
            "deliverable": "A runnable example, test output and a short explanation of your contribution.",
            "scope": "Future project extension" if title else "Future standalone exercise"}


def known_skill(skill, snapshot, cache):
    if skill not in cache:
        cache[skill] = evidence.evaluate(skill, snapshot)
    return cache[skill]

def choose_option(options, snapshot, cache):
    def foundations(skill):
        needed = set()
        for group in links(skill, "strict"):
            if any(known_skill(n, snapshot, cache)["level"] >= 3 for n in group):
                continue
            paths = [foundations(n) | {n} for n in group]
            needed.update(min(paths, key=lambda path: (len(path - needed), sorted(path))))
        return needed

    def option_cost(option):
        gaps = len(foundations(option))
        row = known_skill(option, snapshot, cache)
        return -row["points"], -row["level"], gaps, option
    return min(options, key=option_cost)


def classify(snapshot, insight, p, practice, cache):
    sources = snapshot["_project_sources"]
    tasks = {}
    by_option = {}
    for row in insight["rows"]:
        name = row["skill"]
        options = name.split(" or ")
        option = choose_option(options, snapshot, cache)
        state = row["primary_state"]
        required = name in insight["required"]
        extension = project_extension(option, sources)
        projection = match.project_readiness(insight, {name: "project"})
        category = CATEGORIES.get(state, ("Implementation gap" if extension["project"] else "Learning gap")
                                  if required else "Optional enhancement")
        excerpt = row["excerpt"] or (extension["excerpt"] if state == "verify" else "")
        if state == "verify" and not excerpt:
            neighbour = row["related_via"]
            if neighbour:
                excerpt = known_skill(neighbour, snapshot, cache)["excerpt"]
            elif option == "SQL":
                excerpt = next((line for values in snapshot["sections"].values() for line in values
                                if any(catalog.mentions(term, evidence.affirmative(line)) for term in
                                       ("PostgreSQL", "SQLite", "Query Optimization"))), "")
        effort_range = (5, 11) if state == "missing" and extension["project"] else EFFORT[state]
        extension["hours"] = estimate(state, p, name, (4, 8) if extension["project"] else (5, 10))
        advice = row["coaching"]
        checked = {n: practice[n] for n in options if practice.get(n)}
        supported = [n for n in options if n in PRACTICE_TOPICS]
        assessment = ("Verified through scored practice" if checked else
                      "Awaiting topic assessment" if supported else "No exact-topic assessment in the question bank")
        tasks[name] = {"skill": name, "id": row["identity"]["id"], "option": option, "alternatives": options,
                       "mandatory": required, "state": state, "category": category, "excerpt": excerpt,
                       "reason": row["why"], "action": advice["detail"] if advice else "Retain the reviewed evidence.",
                       "verification": extension["task"], "extension": extension, "hours": estimate(state, p, name, effort_range),
                       "range": effort_range, "gain": projection["delta"], "projected": projection["projected"],
                       "practice_answers": checked, "assessment": assessment, "practice_topics": supported,
                       "assumed_evidence": "Reviewed project implementation",
                       "prior": links(option, "recommended"), "foundations": [], "requires": []}
        by_option.setdefault(option, name)

    def add_foundations(skill, owner):
        for group in links(skill, "strict"):
            if any(known_skill(n, snapshot, cache)["level"] >= 3 for n in group):
                continue
            selected = min(group, key=lambda n: (-known_skill(n, snapshot, cache)["points"], n not in by_option, n))
            node = by_option.get(selected)
            if node and node != owner["skill"]:
                if node not in owner["requires"]:
                    owner["requires"].append(node)
            else:
                add_foundations(selected, owner)
                if selected not in owner["foundations"]:
                    owner["foundations"].append(selected)
    for task in tasks.values():
        if task["state"] == "missing":
            add_foundations(task["option"], task)
    return tasks


def priorities(tasks, hours):
    actionable = [t for t in tasks.values() if t["state"] != "demonstrated"]
    dependents = {n for t in actionable if t["mandatory"] for n in t["requires"]}
    for t in actionable:
        h = t["hours"]
        factors = {"mandatory requirement": 100 * int(t["mandatory"]),
                   "prerequisite for mandatory work": 20 * int(t["skill"] in dependents),
                   "gain per study hour": 10 * t["gain"] / max(h, 1),
                   "verification opportunity": 4 * int(t["state"] in ("verify", "listed")),
                   "compatible project": 3 * int(bool(t["extension"]["project"])),
                   "task fits available time": 2 * int(h <= hours)}
        t["priority"] = round(sum(factors.values()), 2)
        t["priority_reasons"] = {name: round(value, 2) for name, value in factors.items() if value}
    ordered = sorted(actionable, key=lambda t: (-t["priority"], t["skill"]))
    return actionable, ordered


def dependency_order(tasks, selected):
    graph = TopologicalSorter({n: tasks[n]["requires"] for n in selected})
    graph.prepare()
    order = []
    while graph.is_active():
        ready = sorted(graph.get_ready(), key=lambda n: (-tasks[n].get("priority", 0), n))
        order.extend(ready)
        graph.done(*ready)
    return order


def exercise_schedule(tasks, ordered_tasks, preferences):
    schedule = {}
    for name in ordered_tasks:
        for base in tasks[name]["foundations"]:
            schedule.setdefault(base, preferences.effort.get(base, 3))
        schedule[name] = tasks[name]["hours"]
    return schedule


def include_prerequisites(tasks, name, selected):
    if name in selected:
        return
    selected.add(name)
    for dep in tasks[name]["requires"]:
        include_prerequisites(tasks, dep, selected)


def bundles(tasks, insight, hours, p, exact_limit=EXACT_LIMIT, beam_width=BEAM_WIDTH):
    actionable, ordered = priorities(tasks, hours)
    candidates = [t["skill"] for t in ordered if t["mandatory"] or p.include_optional]

    def evaluate(selected):
        ordered_tasks = dependency_order(tasks, selected)
        schedule = exercise_schedule(tasks, ordered_tasks, p)
        cost = sum(schedule.values())
        if cost > hours:
            return None
        mandatory = [n for n in ordered_tasks if tasks[n]["mandatory"]]
        result = match.project_readiness(insight, {n: "project" for n in ordered_tasks})
        return {"selected": ordered_tasks, "schedule": schedule, "hours": cost, "mandatory": mandatory,
                "optional": [n for n in ordered_tasks if not tasks[n]["mandatory"]],
                "remaining": [t["skill"] for t in actionable if t["mandatory"] and t["skill"] not in selected],
                "deferred": [t["skill"] for t in actionable if t["skill"] not in selected],
                "projects": sum(bool(tasks[n]["extension"]["project"]) for n in selected), **{
                    k: result[k] for k in ("current", "projected", "delta")}}

    def rank(b, strategy):
        mandatory, gain, projects = len(b["mandatory"]), b["delta"] or 0, b["projects"]
        if strategy == "Mandatory first":
            objective = (mandatory, gain)
        elif strategy == "Maximum gain":
            objective = (gain, mandatory)
        elif strategy == "Project focused":
            objective = (projects, mandatory, gain)
        else:
            preference = 0
            if p.mode == "project":
                preference = projects
            elif p.mode == "practice":
                preference = sum(tasks[n]["state"] in ("listed", "verify") for n in b["selected"])
            objective = (gain + 2 * mandatory + projects + preference, mandatory)
        return (*objective, -b["hours"], tuple(b["selected"]))

    strategies = ["Mandatory first", "Maximum gain", "Project focused", "Balanced"]
    pool = {frozenset(): evaluate(set())}
    exact = len(candidates) <= exact_limit
    for name in candidates:
        for selected in list(pool):
            expanded = set(selected)
            include_prerequisites(tasks, name, expanded)
            key = frozenset(expanded)
            if key not in pool:
                value = evaluate(expanded)
                if value is not None:
                    pool[key] = value
        if not exact and len(pool) > beam_width:
            keep = set(chain.from_iterable(sorted(pool, key=lambda k: rank(pool[k], strategy),
                                                  reverse=True)[:beam_width] for strategy in strategies))
            pool = {k: pool[k] for k in sorted(keep, key=lambda k: sorted(k))}
    winners = {}
    for strategy in strategies:
        key = max(pool, key=lambda k: rank(pool[k], strategy))
        winners.setdefault(key, {**pool[key], "strategies": []})["strategies"].append(strategy)
    return ordered, list(winners.values()), "Exact enumeration" if exact else f"Bounded beam ({beam_width} per strategy)"



def comparison(snapshot, source, destination, cache, p, plans, tasks):
    origin = catalog.role(source)
    target = catalog.role(destination)
    if not origin or not target:
        raise ValueError("Choose two catalogue roles for comparison.")
    source_options = {n for slot in origin["required"] + origin["preferred"] for n in slot.split(" or ")}
    def shared(slot):
        return bool(source_options.intersection(slot.split(" or ")))
    def target_snapshot(pack):
        return {**snapshot, "target": {"required": pack["required"], "preferred": pack["preferred"]}}
    current = match.insights(target_snapshot(target), evidence_cache=cache)
    rows = classify(snapshot, current, p, {}, cache)
    mandatory = [n for n in current["required"] if not shared(n)]
    optional = [n for n in current["preferred"] if not shared(n)]
    # Compare remaining mandatory work for every destination, using one shared evidence scan.
    packs = catalog.roles()
    slots = list(dict.fromkeys(n for pack in packs.values() for n in pack["required"]))
    all_rows = match.skill_rows(snapshot, slots, evidence_cache=cache)
    hours = {}
    for row in all_rows:
        name, state = row["skill"], row["primary_state"]
        effort_range = EFFORT[state]
        if state == "missing":
            option = choose_option(name.split(" or "), snapshot, cache)
            if project_extension(option, snapshot["_project_sources"])["project"]:
                effort_range = (5, 11)
        hours[name] = estimate(state, p, name, effort_range)
    nearest = sorted(({"name": pack["name"], "hours": sum(hours[n] for n in pack["required"])}
                      for key, pack in packs.items() if key != source), key=lambda r: (r["hours"], r["name"]))
    return {"from": origin["name"], "to": target["name"], "common": [n for n in rows if shared(n)],
            "reusable": [{"skill": n, "state": t["state"], "excerpt": t["excerpt"]} for n,t in rows.items()
                         if t["state"] not in ("missing", "verify")],
            "mandatory": mandatory, "preferred": optional,
            "alternatives": [n for n in rows if " or " in n],
            "additional_hours": sum(rows[n]["hours"] for n in mandatory),
            "remaining_hours": sum(rows[n]["hours"] for n in current["required"]),
            "nearest": nearest[:3],
            "current": current["readiness"],
            "projections": [match.project_readiness(current, {tasks[n]["option"]: "project" for n in b["selected"]})["projected"]
                            for b in plans],
            "extensions": [{"skill": n, **r["extension"]} for n,r in rows.items()
                           if r["state"] != "demonstrated" and r["extension"]["project"]][:3]}


@catalog.cached_skill_scan
def prepare(snapshot, p, practice=None):
    hours = budget(p)
    if sum(len(snapshot.get("target", {}).get(k, [])) for k in ("required", "preferred")) > 200:
        raise ValueError("Review up to 200 requirement slots per preparation plan.")
    snapshot = {**snapshot, "sections": snapshot.get("sections", {}), "decisions": snapshot.get("decisions", {})}
    snapshot["_evidence_index"] = evidence.evidence_index(snapshot)
    snapshot["_project_sources"] = match.project_sources(snapshot)
    cache = {}
    insight = match.insights(snapshot, evidence_cache=cache)
    tasks = classify(snapshot, insight, p, practice or {}, cache)
    allowed = set(tasks) | {n for t in tasks.values() for n in t["foundations"]}
    if p.effort.keys() - allowed:
        raise ValueError("Choose an effort override from the current target or its foundations.")
    ordered, plans, method = bundles(tasks, insight, hours, p)
    transition = None
    if p.to_role or p.from_role:
        transition = comparison(snapshot, p.from_role, p.to_role, cache, p, plans, tasks)
    return {"version": 1, "target": snapshot.get("title", "Reviewed target"),
            "budget": hours, "current": insight["readiness"], "summary": insight["mandatory_status"],
            "optional_count": sum(not t["mandatory"] for t in ordered), "tasks": ordered,
            "demonstrated": [t for t in tasks.values() if t["state"] == "demonstrated"],
            "plans": plans, "method": method, "comparison": transition}
