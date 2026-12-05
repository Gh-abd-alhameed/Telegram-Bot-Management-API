"""The permission catalog must match the routes exactly.

`core/permissions.py` is the single source of truth for the permission
codes. Every protected route declares its code through
`require_permission(permission_code=...)`, and the database must contain
the same codes, otherwise the route answers 403. These tests keep the
three in agreement.
"""

import ast
from pathlib import Path

from core.permissions import ALL_PERMISSION_CODES

API_ROOT = Path(__file__).resolve().parent.parent / "api"


def _permission_codes_used_by_routes() -> set:
    """Collect every ``permission_code=`` constant passed to a route.

    `api/v1/example.py` is a scaffold with placeholders instead of real
    code, so it cannot be parsed and is skipped.

    Both dashboards pass their code positionally
    (``require_permission("dashboard_view")`` /
    ``require_unified_permission("dashboard_view")``), so positional
    arguments of permission helpers are collected too.
    """
    PERMISSION_HELPERS = {
        "require_permission",
        "require_unified_permission",
    }
    used = set()
    for path in API_ROOT.rglob("*.py"):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = getattr(func, "id", None) or getattr(func, "attr", None)
            if name not in PERMISSION_HELPERS:
                continue
            for arg in node.args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    used.add(arg.value)
            for keyword in node.keywords:
                if keyword.arg != "permission_code":
                    continue
                if isinstance(keyword.value, ast.Constant):
                    used.add(keyword.value.value)
    return used


def test_the_catalog_has_no_duplicates():
    assert len(ALL_PERMISSION_CODES) == len(set(ALL_PERMISSION_CODES))


def test_every_catalog_code_is_required_by_a_route():
    """A code no route uses would be dead weight in the catalog."""
    unused = sorted(set(ALL_PERMISSION_CODES) - _permission_codes_used_by_routes())
    assert unused == [], f"permission codes no route requires: {unused}"


def test_every_route_code_is_in_the_catalog():
    """A route may not require a code the database does not hold."""
    unknown = sorted(_permission_codes_used_by_routes() - set(ALL_PERMISSION_CODES))
    assert unknown == [], f"routes require codes that are not catalogued: {unknown}"
