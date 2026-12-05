import ast
import re

FENCE_BLOCK = re.compile(r"```[a-zA-Z0-9_+-]*\n(.*?)```", re.DOTALL)
IMPL_SECTION = re.compile(
    r"^#{1,6}[ \t]*\**[ \t]*Implementation[^\n]*\n.*?(?=^#{1,6}[ \t]|\Z)",
    re.DOTALL | re.MULTILINE,
)


def is_valid_python(code):
    try:
        ast.parse(code)
    except (SyntaxError, ValueError):
        return False
    return True


def trim_to_valid(code, max_trim=30):
    if is_valid_python(code):
        return code
    lines = code.splitlines()
    for _ in range(max_trim):
        text = "\n".join(lines).rstrip()
        try:
            ast.parse(text)
            return text
        except (SyntaxError, ValueError) as exc:
            line = getattr(exc, "lineno", None) or len(lines)
            cut = min(line - 1, len(lines) - 1)
            if cut <= 0:
                return None
            lines = lines[:cut]
    return None


def _is_test_def(node):
    if isinstance(node, ast.FunctionDef):
        if node.name.startswith("test"):
            return True
        return any("fixture" in ast.unparse(d) for d in node.decorator_list)
    if isinstance(node, ast.ClassDef):
        return node.name.startswith("Test")
    return False


def _imports_solution(tree):
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.module == "solution":
            return True
        if isinstance(node, ast.Import) and any(a.name == "solution" for a in node.names):
            return True
    return False


def _imports_module(tree, name):
    for node in tree.body:
        if isinstance(node, ast.Import) and any(a.name == name for a in node.names):
            return True
    return False


def _uses_name(tree, name):
    return any(isinstance(n, ast.Name) and n.id == name for n in ast.walk(tree))


def _is_main_guard(node):
    return (
        isinstance(node, ast.If)
        and isinstance(node.test, ast.Compare)
        and isinstance(node.test.left, ast.Name)
        and node.test.left.id == "__name__"
    )


def sanitize_tests(code):
    trimmed = trim_to_valid(code)
    if trimmed is None:
        return code
    code = trimmed
    tree = ast.parse(code)
    changed = False
    if not _imports_solution(tree):
        body = [
            n
            for n in tree.body
            if not (isinstance(n, (ast.FunctionDef, ast.ClassDef)) and not _is_test_def(n))
        ]
        tree.body = [ast.parse("from solution import *").body[0], *body]
        changed = True
    if _uses_name(tree, "pytest") and not _imports_module(tree, "pytest"):
        tree.body.insert(0, ast.parse("import pytest").body[0])
        changed = True
    return ast.unparse(tree) if changed else code


def sanitize_solution(code):
    trimmed = trim_to_valid(code)
    if trimmed is None:
        return code
    tree = ast.parse(trimmed)
    keep = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test"):
            continue
        if isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
            continue
        if isinstance(node, ast.Assert) or _is_main_guard(node):
            continue
        keep.append(node)
    if not keep:
        return trimmed
    tree.body = keep
    return ast.unparse(tree)


def _has_impl(code):
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return False
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for stmt in node.body:
                if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant):
                    continue
                if isinstance(stmt, ast.Pass):
                    continue
                return True
    return False


def strip_implementation(spec):
    spec = FENCE_BLOCK.sub(lambda m: "" if _has_impl(m.group(1)) else m.group(0), spec)
    return IMPL_SECTION.sub("", spec)