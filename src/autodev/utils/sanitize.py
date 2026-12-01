import ast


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


def _is_main_guard(node):
    return (
        isinstance(node, ast.If)
        and isinstance(node.test, ast.Compare)
        and isinstance(node.test.left, ast.Name)
        and node.test.left.id == "__name__"
    )


def sanitize_tests(code):
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return code
    if _imports_solution(tree):
        return code
    body = [
        n
        for n in tree.body
        if not (isinstance(n, (ast.FunctionDef, ast.ClassDef)) and not _is_test_def(n))
    ]
    tree.body = [ast.parse("from solution import *").body[0], *body]
    return ast.unparse(tree)


def sanitize_solution(code):
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return code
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
        return code
    tree.body = keep
    return ast.unparse(tree)