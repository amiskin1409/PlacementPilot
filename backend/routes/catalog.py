"""Read-only catalogue endpoints: roles, skills and curated resources."""
from fastapi import APIRouter, HTTPException

from ..catalog import CATEGORY, RELATED, SKILLS, category, resources, role, roles

router = APIRouter(prefix="/api", tags=["catalogue"])


@router.get("/roles")
def list_roles():
    return [{"id": role_id, **pack} for role_id, pack in roles().items()]


@router.get("/roles/{role_id}")
def get_role(role_id: str):
    pack = role(role_id)
    if not pack:
        raise HTTPException(404, "Unknown role.")
    return pack


@router.get("/skills")
def list_skills():
    return [
        {"name": name, "category": category(name), "related": RELATED.get(name, {})}
        for name in SKILLS
    ]


@router.get("/resources/{skill}")
def get_resources(skill: str):
    items = resources().get(skill, [])
    if not items:
        from ..roadmap import fallback_resources

        items = fallback_resources(skill)
    return {"skill": skill, "category": category(skill), "resources": items}


@router.get("/catalog")
def overview():
    return {
        "roles": len(roles()),
        "skills": len(SKILLS),
        "categories": {name: len(items) for name, items in CATEGORY.items()},
    }
