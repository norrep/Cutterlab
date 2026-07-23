"""AST regression guards for W1-W3 structural soft-fail ownership.

Reduced precommit addendum: only heal/watertight and make_ring AST guards.
Chord / simplify_mesh soft-fail behavior is Wave4 / pre-HEAD engine lot - not W1-W3-owned.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_no_bare_except_pass_in_critical_heal_and_watertight() -> None:
    source = (ROOT / "cutter_engine.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    critical = {"_heal_silhouette", "make_watertight", "build_wall", "_validate_fabrication_mesh"}
    offenders: list[str] = []

    class Visitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self.stack: list[str] = []

        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            self.stack.append(node.name)
            self.generic_visit(node)
            self.stack.pop()

        def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
            fn = self.stack[-1] if self.stack else ""
            if fn not in critical:
                return
            body = node.body
            if len(body) == 1 and isinstance(body[0], ast.Pass):
                if node.type is None:
                    offenders.append(f"{fn}:bare_except_pass")
                elif isinstance(node.type, ast.Name) and node.type.id == "Exception":
                    offenders.append(f"{fn}:Exception_pass")
            self.generic_visit(node)

    Visitor().visit(tree)
    assert offenders == [], f"soft-fail silencieux restants : {offenders}"


def test_make_ring_has_no_silent_valueerror_pass() -> None:
    source = (ROOT / "cutter_engine.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    offenders: list[str] = []

    class Visitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self.stack: list[str] = []

        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            self.stack.append(node.name)
            self.generic_visit(node)
            self.stack.pop()

        def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
            fn = self.stack[-1] if self.stack else ""
            if fn not in {"make_ring", "_try_reunify_ring_fragments"}:
                return
            names: list[str] = []
            if node.type is None:
                names = ["bare"]
            elif isinstance(node.type, ast.Name):
                names = [node.type.id]
            elif isinstance(node.type, ast.Tuple):
                names = [
                    elt.id for elt in node.type.elts if isinstance(elt, ast.Name)
                ]
            forbidden = {"Exception", "ValueError", "TypeError", "AttributeError", "bare"}
            if forbidden.intersection(names):
                body_pass = len(node.body) == 1 and isinstance(node.body[0], ast.Pass)
                offenders.append(f"{fn}:{','.join(names)}{':pass' if body_pass else ''}")
            self.generic_visit(node)

    Visitor().visit(tree)
    assert offenders == [], f"catch interdit dans make_ring : {offenders}"
