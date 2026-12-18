"""Synthetic regression cases for the résumé-to-analysis path."""
from pathlib import Path
import os
import unittest
from unittest.mock import patch

from . import catalog, evidence, llm, match
from .metrics import METRIC

PRIVATE_RESUME = Path(os.environ.get("PLACEMENT_TEST_RESUME") or "local_tests/resume.pdf")


class CareerAnalysisTests(unittest.TestCase):
    def test_heading_and_project_stack(self):
        raw = ("Technical Expertise: Python\nPROJECTS — Gen AI / Agentic AI\nLibrary assistant\n"
               "Built a Python tool to search reference books.\nTechnologies: FastAPI\n"
               "Campus planner\nDeveloped a Java scheduler for our department.\nStack: SQLite")
        sections = evidence.resume_sections(raw)
        self.assertEqual(len(evidence.project_blocks(sections["projects"])), 2)
        snapshot = {"sections": sections, "decisions": {}}
        for skill, project, points in [("FastAPI", "Library assistant", 0.5),
                                       ("SQLite", "Campus planner", 0.5),
                                       ("Python", "Library assistant", 1)]:
            row = evidence.evaluate(skill, snapshot)
            self.assertEqual((row["project"], row["points"]), (project, points))
        self.assertIsNone(evidence._heading("Projects prepared me for teamwork."))

    def test_required_and_preferred(self):
        fields = evidence.parse_target("Role: Generative AI Engineer Intern.\nRequired skills:\nPython, LangChain, LangGraph, RAG, FAISS and FastAPI.\n"
                                       "Preferred skills:\nDocker, OpenRouter and Streamlit.")
        self.assertEqual(fields["required"], ["Python", "LangChain", "LangGraph",
                         "Retrieval-Augmented Generation", "FAISS", "FastAPI"])
        self.assertEqual(fields["preferred"], ["Docker", "OpenRouter", "Streamlit"])
        mixed = evidence.parse_target("Required: Java or Python and SQL; preferred: Docker and Git")
        self.assertEqual(mixed["required"], ["Java or Python", "SQL"])
        self.assertEqual(mixed["preferred"], ["Docker", "Git"])
        self.assertEqual(evidence.parse_target("Required: Python and NewToolZX")["required"],
                         ["Python", "NewToolZX"])

    def test_free_form_requirements_do_not_inflate_the_gap(self):
        for separator in (", but ", ", ", " and ", ". "):
            with self.subTest(separator=separator):
                notice = f"Python is required{separator}Docker is preferred. No Kubernetes experience is required."
                fields = evidence.parse_target(notice)
                self.assertEqual(fields["required"], ["Python"])
                self.assertEqual(fields["preferred"], ["Docker"])
                result = match.insights({"sections": {"skills": ["Python"]}, "target": fields})
                self.assertEqual(result["required_score"], 100)
                self.assertEqual(result["preferred_score"], 0)

    def test_waived_skills_and_thresholds(self):
        fields = evidence.parse_target("Required: Java and Docker is not required.\n"
                                       "Minimum 2 years of experience with SQL.\n"
                                       "Preferred: Git\nKubernetes is not necessary.\nStreamlit")
        self.assertEqual(fields["required"], ["Java", "SQL"])
        self.assertEqual(fields["preferred"], ["Git", "Streamlit"])
        self.assertEqual(fields["eligibility"], ["Minimum 2 years of experience with SQL."])
        degree = evidence.parse_target("Minimum qualifications: A degree in computer science or equivalent experience.")
        self.assertEqual(degree["required"], [])
        self.assertEqual(len(degree["eligibility"]), 1)

    def test_unresolved_clause_survives_review_and_ai_requires_source_text(self):
        from .routes.ai import RequirementReview, suggest_requirements
        clause = "work across customer operations using NimbusWidget"
        fields = evidence.parse_target("Required: SQL and " + clause)
        self.assertEqual(fields["required"], ["SQL"])
        self.assertEqual(fields["review"], [clause])
        mixed = evidence.parse_target("Required: connect Python services securely with NimbusWidget")
        self.assertEqual(mixed["required"], ["Python", "NimbusWidget"])
        self.assertEqual(len(mixed["review"]), 1)
        body = RequirementReview(clauses=fields["review"])
        with patch("backend.llm.settings", return_value={"enabled": True}), patch("backend.llm.chat_json") as provider:
            provider.return_value = {"suggestions": [{"clause": 0, "skill": "NimbusWidget"},
                                                     {"clause": 0, "skill": "Rust"},
                                                     {"clause": 9, "skill": "customer"}]}
            result = suggest_requirements(body, {})
            # NimbusWidget is not in the catalogue, so it stays uncertain for review
            # rather than being offered as an automatically addable skill.
            self.assertEqual(result["suggestions"], [])
            self.assertEqual(result["uncertain"][0]["span"], "NimbusWidget")
            self.assertEqual(result["uncertain"][0]["clause"], clause)
            # A known catalogue alias is mapped to its canonical name and id.
            provider.return_value = {"suggestions": [{"clause": 0, "skill": "k8s"}]}
            mapped = suggest_requirements(RequirementReview(clauses=["Deploy services on k8s."]), {})
            self.assertEqual(mapped["suggestions"], [{
                "clause": "Deploy services on k8s.", "skill": "Kubernetes", "span": "k8s",
                "canonical": "Kubernetes", "canonical_id": "kubernetes",
            }])

    def test_failed_sqlite_migration_preserves_existing_data_and_can_retry(self):
        import tempfile
        from sqlalchemy import create_engine, inspect, text
        from sqlalchemy.exc import SQLAlchemyError
        from . import db
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            engine = create_engine("sqlite:///" + (root / "legacy.db").as_posix())
            try:
                with patch.object(db, "engine", engine), patch.object(db, "MIGRATIONS", root):
                    (root / "001.sql").write_text("CREATE TABLE profiles (name TEXT);", encoding="utf8")
                    db.migrate()
                    with engine.begin() as conn:
                        conn.execute(text("INSERT INTO profiles VALUES ('fixture')"))
                    upgrade = root / "002.sql"
                    upgrade.write_text("ALTER TABLE profiles ADD COLUMN role TEXT; INVALID SQL;", encoding="utf8")
                    with self.assertRaises(SQLAlchemyError):
                        db.migrate()
                    self.assertEqual([col["name"] for col in inspect(engine).get_columns("profiles")], ["name"])
                    upgrade.write_text("ALTER TABLE profiles ADD COLUMN role TEXT;", encoding="utf8")
                    db.migrate()
                    db.migrate()
                    with engine.connect() as conn:
                        self.assertEqual(conn.execute(text("SELECT name,role FROM profiles")).one(), ("fixture", None))
            finally:
                engine.dispose()

    def test_career_paths_require_demonstrated_evidence(self):
        raw = "Projects\nBuilt a Java system that records each library loan."
        paths = match.role_fit_breakdown({"raw": raw, "sections": evidence.resume_sections(raw)})["paths"]
        self.assertTrue(paths)
        self.assertTrue(all("Java" in path["demonstrated"] for path in paths))
        self.assertFalse(match.role_fit_breakdown({"sections": {"skills": ["Java"]}})["paths"])

    def test_contacts_and_ambiguity(self):
        text = "https://github.com/python/aws python@example.org"
        for skill in ["Git", "GitHub", "Python", "AWS"]:
            self.assertFalse(catalog.mentions(skill, text))
        for skill, line in [("Java", "JavaScript"), ("Go", "go to work"),
                            ("C", "C++"), ("SQL", "NoSQL"), ("React", "React Native")]:
            self.assertFalse(catalog.mentions(skill, line))

    def test_contextual_metrics(self):
        for line in ["graduated in 2024", "processed registration 90002", "Python 3.12", "users sent requests"]:
            self.assertIsNone(METRIC.search(line))
        for line in ["Reduced response latency by 35%.", "Processed 10,000 documents.",
                     "Achieved 92% validation accuracy.", "Supported 500 concurrent users.",
                     "Reduced execution time from five seconds to two seconds."]:
            self.assertIsNotNone(METRIC.search(line))

    def test_alternatives_and_normalization(self):
        snapshot = {"sections": {"projects": ["Built a Java service for tracking campus events."]},
                    "target": evidence.parse_target("Required: Python or Java and Kubernetes")}
        result = match.insights(snapshot, {"preferred": ["SQL"]})
        self.assertEqual(result["required_score"], 50)
        self.assertIsNone(result["preferred_score"])
        self.assertAlmostEqual(sum(row["weight"] for row in result["readiness_components"]), 1)
        self.assertEqual(result["readiness"], match.insights(snapshot)["readiness"])
        self.assertIsNone(match.insights({"sections": {}})["readiness"])

    def test_heading_subtitles_and_bare_stacks(self):
        sections = evidence.resume_sections(
            "PROJECTS — GEN AI / AGENTIC AI\nCorporate Agentic Hive\n"
            "Python, LangGraph, FAISS\nBuilt a supervisor graph for research tasks.\n"
            "AGENTIC RESEARCH ASSISTANT\nA multi-agent writing assistant.\n"
            "Stack: Python, Chroma\n")
        self.assertEqual(sections["projects"][0], "Corporate Agentic Hive")
        blocks = evidence.project_blocks(sections["projects"])
        self.assertEqual([block["title"] for block in blocks],
                         ["Corporate Agentic Hive", "AGENTIC RESEARCH ASSISTANT"])
        # A bare technology line stays with its project instead of becoming a title.
        self.assertIn("Python, LangGraph, FAISS", blocks[0]["lines"])
        self.assertIn("LangGraph", evidence.describe_project(blocks[0])["technologies"])
        self.assertIn("Chroma", evidence.describe_project(blocks[1])["technologies"])
        # A colon heading still keeps its content.
        self.assertEqual(evidence._heading("Technical Skills: Python, Java"),
                         ("skills", "Python, Java"))
        self.assertIsNone(evidence._heading("Projects prepared me for teamwork."))

    def test_evidence_levels_and_source_priority(self):
        sections = {"skills": ["Python", "FAISS"],
                    "projects": ["Handbook assistant", "Built a Python RAG service for 500 users.",
                                 "Technologies: FAISS, LangGraph"]}
        snapshot = {"sections": sections, "decisions": {}}
        python = evidence.evaluate("Python", snapshot)
        self.assertEqual((python["level"], python["level_label"]), (4, "Detailed evidence"))
        # Listed only in a stack: associated, never demonstrated.
        stack = evidence.evaluate("FAISS", snapshot)
        self.assertEqual((stack["points"], stack["level"], stack["project"]),
                         (0.5, 2, "Handbook assistant"))
        self.assertIn("unverified", stack["why"])
        listed = evidence.evaluate("Python", {"sections": {"skills": ["Python"]}, "decisions": {}})
        self.assertEqual((listed["level"], listed["source"]), (1, "skills"))
        missing = evidence.evaluate("Kubernetes", snapshot)
        self.assertEqual((missing["level"], missing["verification"]), (0, "none"))
        # Source priority: a project stack beats a duplicate skills-list entry.
        both = {"sections": {"skills": ["LangGraph"],
                             "projects": ["Assistant", "Stack: LangGraph"]}, "decisions": {}}
        self.assertEqual(evidence.evaluate("LangGraph", both)["source"], "projects")

    def test_ambiguous_tokens_and_taxonomy(self):
        for skill, line, expected in [("Go", "Languages: Python, Go, Rust", True),
                                      ("Go", "go to work every day", False),
                                      ("MCP", "Required: MCP, FastAPI", True),
                                      ("MCP", "MCP", True),
                                      ("SQL", "NoSQL", False)]:
            with self.subTest(skill=skill, line=line):
                self.assertEqual(catalog.mentions(skill, line), expected)
        # Modern AI and professional skills remain catalogued after the version bump.
        for name in ["LangGraph", "Vector Search", "Agent Observability",
                     "Technical Documentation", "Natural Language Processing"]:
            self.assertEqual(catalog.skill_identity(name)["status"], "catalogued", name)
        self.assertEqual(catalog.category("React"), "Frontend")
        self.assertEqual(catalog.category("LangGraph"), "AI providers")
        self.assertGreaterEqual(catalog.TAXONOMY_VERSION, 2)

    def test_requirement_framing_is_removed_but_unknown_terms_survive(self):
        cases = [
            ("You should have experience with NimbusWidget.",
             ["NimbusWidget"]),
            ("Candidates must have hands-on experience with Terraform and Docker.",
             ["Terraform", "Docker"]),
            ("Required: proficiency in NimbusWidget and knowledge of Qdrant",
             ["NimbusWidget", "Qdrant"]),
        ]
        for notice, expected in cases:
            with self.subTest(notice=notice):
                self.assertEqual(evidence.parse_target(notice)["required"], expected)
        # A sentence fragment must not become a requirement.
        self.assertEqual(evidence.parse_target("You should have experience with our platform.")["required"], [])

    def test_readiness_normalization_and_bounds(self):
        target = {"required": ["Python", "Kubernetes"], "preferred": []}
        result = match.insights({"sections": {"skills": ["Python"]}, "target": target})
        self.assertEqual(result["required_score"], 50)
        self.assertIsNone(result["preferred_score"])
        self.assertAlmostEqual(sum(row["weight"] for row in result["readiness_components"]), 1)
        self.assertTrue(all(row["original_weight"] > 0 for row in result["readiness_components"]))
        self.assertTrue(0 <= result["readiness"] <= 100)
        self.assertFalse(result["readiness_insufficient"])
        empty = match.insights({"sections": {}})
        self.assertIsNone(empty["readiness"])
        self.assertTrue(empty["readiness_insufficient"])
        # Preferences never replace a missing mandatory requirement.
        weak = match.insights({"sections": {"skills": ["Docker"]},
                               "target": {"required": ["Kubernetes"], "preferred": ["Docker"]}})
        self.assertEqual((weak["required_score"], weak["preferred_score"]), (0, 100))
        self.assertLess(weak["readiness"], 60)

    def test_unknown_job_requirements_are_kept_for_evaluation(self):
        notice = ("Role: Generative AI Engineer Intern\nRequired skills:\n"
                  "Python, LangChain, LangGraph, RAG, FAISS and FastAPI.\n"
                  "Preferred skills:\nDocker, OpenRouter and Streamlit.")
        target = evidence.parse_target(notice)
        self.assertEqual(len(target["required"]), 6)
        self.assertEqual(len(target["preferred"]), 3)
        snapshot = {"sections": {"skills": ["Python", "LangGraph"]}, "target": target}
        result = match.insights(snapshot)
        self.assertEqual(len(result["rows"]), 9)
        self.assertEqual(result["unknown_requirements"], [])
        provisional = match.insights({"sections": {"skills": []},
                                      "target": {"required": ["NewToolZX"], "preferred": []}})
        self.assertEqual(provisional["unknown_requirements"], ["NewToolZX"])
        self.assertEqual(provisional["rows"][0]["identity"]["status"], "provisional")
        self.assertEqual(provisional["required_score"], 0)

    def test_related_skill_never_satisfies_requirement(self):
        result = match.insights({"sections": {"skills": ["Python"]}, "target": {"required": ["Machine Learning"]}})
        row = result["rows"][0]
        self.assertFalse(row["present"])
        self.assertEqual(row["related_via"], "Python")
        self.assertLess(row["related"], 0.5)
        self.assertEqual(result["required_score"], 0)

    def test_taxonomy_identity(self):
        unknown = catalog.skill_identity("NimbusWidget")
        self.assertEqual(unknown["id"], catalog.skill_identity("nimbuswidget")["id"])
        self.assertEqual(unknown["status"], "provisional")
        self.assertEqual(catalog.skill_identity("K8s")["id"], catalog.skill_identity("Kubernetes")["id"])

    def test_project_metrics_and_references(self):
        raw = ["Handbook assistant", "Built a Python service for 500 users.",
               "Reduced latency by 35%.", "Saved USD 200.", "https://github.com/example/project"]
        block = evidence.describe_project(evidence.project_blocks(raw)[0])
        self.assertEqual([metric["kind"] for metric in block["metrics"]], ["scale", "performance", "business impact"])
        self.assertEqual(block["repositories"], [raw[-1]])
        self.assertNotIn("Git", block["technologies"])

    @unittest.skipUnless(PRIVATE_RESUME.is_file(), "Private résumé PDF unavailable")
    def test_private_resume(self):
        from pypdf import PdfReader
        from backend.documents import page_text
        raw = "\n".join(page_text(page) for page in PdfReader(PRIVATE_RESUME).pages)
        self.assertTrue(raw.strip(), "PDF has no extractable text")
        sections = evidence.resume_sections(raw)
        target = evidence.parse_target("Required: Python, LangChain, LangGraph, RAG, FAISS, FastAPI\n"
                                       "Preferred: Docker, OpenRouter, Streamlit")
        snapshot = {"sections": sections, "original": raw, "target": target}
        first = match.insights(snapshot)
        self.assertTrue(len(first["rows"]) == 9)
        self.assertTrue(first["readiness"] == match.insights(snapshot)["readiness"])
        self.assertTrue(all(row["excerpt"] in raw or row["excerpt"] in
                            "\n".join(sum(sections.values(), [])) for row in first["rows"]))
        # Numeric checks and generic messages avoid printing private text on failure.
        self.assertEqual(len(evidence.project_blocks(sections["projects"])), 3, "Expected three reviewed projects")

    @patch("backend.llm.settings", return_value={"enabled": True})
    @patch("backend.llm.chat_json")
    def test_provider_chooses_only_existing_edits(self, chat, settings):
        original = ["I built a tool. Contact me at synthetic@example.org"]
        edit = ["Built a tool. Contact me at synthetic@example.org"]
        chat.return_value = {"edits": ["Invent a qualification"]}
        self.assertIsNone(llm.choose_wording(original, edit))
        chat.return_value = {"edits": [0]}
        self.assertEqual(llm.choose_wording(original, edit), edit)
        self.assertNotIn("synthetic@example.org", chat.call_args.args[1])


if __name__ == "__main__":
    unittest.main()
