import ast
import collections
from pathlib import Path

p = Path("app.py")
mod = ast.parse(p.read_text(encoding="utf-8"))

funcs = []
for node in mod.body:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        funcs.append((node.name, node.lineno))

by_name = collections.defaultdict(list)
for name, line in funcs:
    by_name[name].append(line)

dups = {name: lines for name, lines in by_name.items() if len(lines) > 1}

print(f"Top-level functions: {len(funcs)}")
print(f"Duplicate function names: {len(dups)}")
for name, lines in sorted(dups.items()):
    print(name, lines)

class DefaultsVisitor(ast.NodeVisitor):
    def visit_Assign(self, node):
        if any(isinstance(t, ast.Name) and t.id == "defaults" for t in node.targets):
            if isinstance(node.value, ast.Dict):
                keys = []
                for key in node.value.keys:
                    if isinstance(key, ast.Constant):
                        keys.append(key.value)
                counts = collections.Counter(keys)
                duplicated = {k: v for k, v in counts.items() if v > 1}
                if duplicated:
                    print("Duplicated defaults keys:", duplicated)
        self.generic_visit(node)

DefaultsVisitor().visit(mod)
