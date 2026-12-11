"""Small labelled synthetic evaluation. Run with python -m backend.evaluate."""
import json
from statistics import median
from time import perf_counter

from . import evidence, match

# Each entry specifies text, skills to check and the subset supported by the text.
CASES = [
    ("fresher", "Built a Java library tracker with SQL queries.", ["Java", "SQL", "JavaScript"], ["Java", "SQL"]),
    ("retrieval", "Stack: RAG, FAISS, FastAPI", ["Retrieval-Augmented Generation", "FAISS", "FastAPI", "Docker"], ["Retrieval-Augmented Generation", "FAISS", "FastAPI"]),
    ("agents", "Implemented a LangGraph agent with LangChain tools.", ["LangGraph", "LangChain", "OpenRouter"], ["LangGraph", "LangChain"]),
    ("analytics", "Built an Excel dashboard in Power BI.", ["Excel", "Power BI", "Python"], ["Excel", "Power BI"]),
    ("pipelines", "Developed Kafka pipelines on AWS.", ["Kafka", "AWS", "Azure"], ["Kafka", "AWS"]),
    ("operations", "Deployed Docker containers with Terraform.", ["Docker", "Terraform", "Kubernetes"], ["Docker", "Terraform"]),
    ("security", "Reviewed OAuth 2.0 authorization flows.", ["OAuth 2.0", "Wireshark"], ["OAuth 2.0"]),
    ("mobile", "Shipped a React Native app.", ["React Native", "React", "Swift"], ["React Native"]),
    ("beginner", "Portfolio: https://github.com/python/aws", ["Git", "Python", "AWS"], []),
    ("emerging", "Stack: NimbusWidget", ["NimbusWidget", "Java"], ["NimbusWidget"]),
    ("unusual layout", "TECHNICAL EXPERTISE: JS, K8s", ["JavaScript", "Kubernetes", "Java"], ["JavaScript", "Kubernetes"]),
    ("typos", "Database: SQLlite, postgresSQL", ["SQL", "PostgreSQL", "SQLite"], ["SQL", "PostgreSQL", "SQLite"]),
    ("nosql", "Used NoSQL stores for sessions.", ["SQL"], []),
    ("go prose", "I go to work by bus.", ["Go"], []),
    ("go listed", "Languages: Python, Go, Rust", ["Go"], ["Go"]),
    ("mcp", "Built an MCP server for internal tools.", ["Model Context Protocol"], ["Model Context Protocol"]),
    ("dates and versions", "Graduated 2024. Python 3.12. Contact 9876543210.", ["Python"], ["Python"]),
    ("framed requirement", "Candidates must have hands-on experience with NimbusWidget.", ["NimbusWidget"], ["NimbusWidget"]),
]

STRUCTURE_CASES = [
    ("uppercase subtitle",
     "PROJECTS — GEN AI / AGENTIC AI\nCorporate Agentic Hive\nPython, LangGraph, FAISS\n"
     "Built a supervisor graph for research tasks.\n", ["Corporate Agentic Hive"]),
    ("bare stack",
     "PROJECTS\nRAG Knowledge Assistant\nPython, Chroma\nDeveloped a retrieval pipeline.\n",
     ["RAG Knowledge Assistant"]),
    ("two projects",
     "PROJECTS\nHandbook assistant\nBuilt a Python tool.\nTechnologies: FastAPI\n"
     "Campus planner\nDeveloped a Java scheduler.\nStack: SQLite\n",
     ["Handbook assistant", "Campus planner"]),
    ("dash title",
     "PROJECTS\nLibrary assistant — campus edition\nBuilt a Python tool.\n",
     ["Library assistant — campus edition"]),
]

REQUIREMENT_CASES = [
    ("nine skills",
     "Role: Generative AI Engineer Intern\nRequired skills:\nPython, LangChain, LangGraph, RAG, FAISS and FastAPI.\n"
     "Preferred skills:\nDocker, OpenRouter and Streamlit.\n",
     ["Python", "LangChain", "LangGraph", "Retrieval-Augmented Generation", "FAISS", "FastAPI"],
     ["Docker", "OpenRouter", "Streamlit"]),
    ("alternatives", "Required: Java or Python and SQL; preferred: Docker and Git",
     ["Java or Python", "SQL"], ["Docker", "Git"]),
    ("unknown prose", "You should have experience with NimbusWidget.",
     ["NimbusWidget"], []),
    ("waived", "Required: Java and Docker is not required. Preferred: Git",
     ["Java"], ["Git"]),
]


def presence_eval(engine=match):
    hits = extra = missed = 0
    durations = []
    differences = []
    for label, line, targets, expected in CASES:
        snapshot = {"original": line, "sections": {"projects": [line]}, "decisions": {}}
        start = perf_counter()
        rows = engine.skill_rows(snapshot, targets)
        durations.append((perf_counter() - start) * 1000)
        detected = {row["skill"] for row in rows if row["present"]}
        expected = set(expected)
        hits += len(detected & expected)
        extra += len(detected - expected)
        missed += len(expected - detected)
        if detected != expected:
            differences.append(label)
    return {"profiles": len(CASES), "true_positive": hits, "false_positive": extra,
            "false_negative": missed, "precision": hits / (hits + extra),
            "recall": hits / (hits + missed), "f1": 2 * hits / (2 * hits + extra + missed),
            "median_ms": round(median(durations), 3), "mismatches": differences}


def structure_eval():
    correct = 0
    differences = []
    for label, raw, expected in STRUCTURE_CASES:
        sections = evidence.resume_sections(raw)
        titles = [block["title"] for block in evidence.project_blocks(sections["projects"])]
        if titles == expected:
            correct += 1
        else:
            differences.append({"case": label, "expected": expected, "actual": titles})
    return {"cases": len(STRUCTURE_CASES), "correct": correct,
            "accuracy": correct / len(STRUCTURE_CASES), "mismatches": differences}


def requirement_eval():
    correct = 0
    differences = []
    for label, raw, expected_required, expected_preferred in REQUIREMENT_CASES:
        target = evidence.parse_target(raw)
        if target["required"] == expected_required and target["preferred"] == expected_preferred:
            correct += 1
        else:
            differences.append({"case": label, "required": target["required"],
                                "preferred": target["preferred"]})
    return {"cases": len(REQUIREMENT_CASES), "correct": correct,
            "accuracy": correct / len(REQUIREMENT_CASES), "mismatches": differences}


def evaluate(engine=match):
    return {**presence_eval(engine), "structure": structure_eval(),
            "requirements": requirement_eval()}


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
