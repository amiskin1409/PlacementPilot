# Skill taxonomy

Version 2 defines 365 entries in `backend/data/skills.json`. Each record has a stable `id`, display `name`, `aliases`, `category` and a weighted `related` map. Optional fields are `subcategory`, `prerequisites`, `roles`, `description` and `ambiguity`. Adding a skill is an editorial data change: edit the JSON and bump `version`; no matching code changes are required. Keep an existing `id` stable when changing a display name.

Categories are stored as short slugs (`language`, `frontend`, `genai`, `agentic`, `vector`, `data_engineering`, `security`, `devops`, `mobile`, `testing`, `embedded`, `product`, `soft`, `tools`, `other`, …). `backend/catalog.py` resolves each slug, and legacy long labels, to one human label through `CATEGORY_LABELS`, so the interface never shows two names for the same domain.

## Matching rules

- The longest bounded alias wins, so `React Native` and `React` stay distinct, and `ReAct` is not read as `React`.
- Canonical names take precedence over colliding aliases.
- Contact metadata is excluded: URLs and email addresses are stripped before any skill scan, including the literal fallback for uncatalogued names.
- Two English-word collisions require context. `Go` is accepted as a language only when the line frames it as a skill (`Languages: …`, `experience with Go`, `Go,` in a list) or when it is the whole line. `MCP` is accepted when the protocol, agent, tool or server context is present, when it is a whole-line item, or when it is a comma/pipe-delimited list item.
- `SQLite` and `PostgreSQL` tolerate a one-edit spelling variation and the joined forms `sqllite` / `postgresSQL`; `NoSQL` never counts as `SQL`.
- An unfamiliar explicit requirement is preserved in the reviewed target with a provisional ID and matched by its literal text. It does not modify the shared taxonomy.

## Evidence levels

Each evaluated skill carries a documented level. It describes strength of proof, not proficiency, and repeated mentions never raise it:

| Level | Label | Meaning |
|---|---|---|
| 0 | No evidence | Not found in the résumé text. |
| 1 | Listed | Appears only in a skills list or summary. |
| 2 | Associated | Appears in a project, experience or education section without a concrete activity (for example, a bare stack line). |
| 3 | Demonstrated | Named inside a concrete activity. |
| 4 | Detailed evidence | Demonstrated with a contextual measurement or a repository link. |

Run the career analysis regressions after edits and inspect collisions before adding short aliases. Prerequisite and transferability classifications across the full catalogue remain incomplete; the optional metadata fields are populated for a small, high-value subset (agentic, retrieval and prompt skills) rather than every entry.
