# -*- coding: utf-8 -*-
"""Ловит UnboundLocalError до релиза.

Если функция присваивает имени, которое существует на уровне модуля, но не
объявила его `global`, Python делает это имя локальным для всей функции —
и чтение до присваивания падает (как story_step в update()).

Запуск: python3 tools/check_locals.py [файлы...]
"""
import ast
import sys


class ScopeVisitor(ast.NodeVisitor):
    """Собирает имена, присваиваемые в текущей области видимости.

    Вложенные функции/классы/лямбды/компрессии не посещаются — у них своя
    область видимости.
    """
    def __init__(self):
        self.names = set()

    def visit_FunctionDef(self, node):
        return

    visit_AsyncFunctionDef = visit_FunctionDef
    visit_ClassDef = visit_FunctionDef
    visit_Lambda = visit_FunctionDef
    visit_ListComp = visit_FunctionDef
    visit_SetComp = visit_FunctionDef
    visit_DictComp = visit_FunctionDef
    visit_GeneratorExp = visit_FunctionDef

    def _bind(self, target):
        # привязывают только Name и распаковка кортежей/списков;
        # `obj.attr = x` и `d[k] = x` имя не привязывают
        if isinstance(target, ast.Name):
            self.names.add(target.id)
        elif isinstance(target, (ast.Tuple, ast.List)):
            for e in target.elts:
                self._bind(e)
        elif isinstance(target, ast.Starred):
            self._bind(target.value)

    def visit_Assign(self, node):
        for t in node.targets:
            self._bind(t)
        self.generic_visit(node)

    def visit_AugAssign(self, node):
        self._bind(node.target)
        self.generic_visit(node)

    def visit_AnnAssign(self, node):
        self._bind(node.target)
        self.generic_visit(node)

    def visit_NamedExpr(self, node):
        self._bind(node.target)
        self.generic_visit(node)

    def visit_For(self, node):
        self._bind(node.target)
        self.generic_visit(node)

    visit_AsyncFor = visit_For

    def visit_With(self, node):
        for item in node.items:
            if item.optional_vars is not None:
                self._bind(item.optional_vars)
        self.generic_visit(node)

    visit_AsyncWith = visit_With

    def visit_ExceptHandler(self, node):
        if node.name:
            self.names.add(node.name)
        self.generic_visit(node)

    def visit_Import(self, node):
        for a in node.names:
            self.names.add((a.asname or a.name).split(".")[0])

    visit_ImportFrom = visit_Import


def scope_names(statements):
    v = ScopeVisitor()
    for stmt in statements:
        v.visit(stmt)
    return v.names


def declared_globals(fn):
    out = set()

    def walk(stmts):
        for s in stmts:
            if isinstance(s, ast.Global):
                out.update(s.names)
                continue
            if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef,
                              ast.ClassDef, ast.Lambda)):
                continue
            if isinstance(s, (ast.ListComp, ast.SetComp, ast.DictComp,
                              ast.GeneratorExp)):
                continue
            for child in ast.iter_child_nodes(s):
                if isinstance(child, ast.stmt):
                    walk([child])

    walk(list(fn.body))
    return out


def scope_name_nodes(statements):
    """Все узлы Name в текущей области видимости (без вложенных областей)."""
    out = []

    class V(ast.NodeVisitor):
        def visit_FunctionDef(self, node):
            return

        visit_AsyncFunctionDef = visit_FunctionDef
        visit_ClassDef = visit_FunctionDef
        visit_Lambda = visit_FunctionDef
        visit_ListComp = visit_FunctionDef
        visit_SetComp = visit_FunctionDef
        visit_DictComp = visit_FunctionDef
        visit_GeneratorExp = visit_FunctionDef

        def visit_Name(self, node):
            out.append(node)

    v = V()
    for stmt in statements:
        v.visit(stmt)
    return out


def first_use_is_load(statements, name, fn_body=None):
    """True, если чтение имени рискованно: первое появление — это чтение,
    либо запись стоит во вложенной ветке (if/while/for/try) и после неё есть
    чтение — тогда ветка может не выполниться и чтение упадёт."""
    hits = [n for n in scope_name_nodes(statements) if n.id == name]
    if not hits:
        return False
    hits.sort(key=lambda n: (n.lineno, n.col_offset))
    first = hits[0]
    if isinstance(first.ctx, ast.Load):
        return True
    # первая запись — во вложенной ветке?
    if fn_body is not None:
        d = find_depth(fn_body, first, 0)
        if d:
            return True
    return False


def find_depth(stmts, target, depth=0):
    """Насколько глубоко (в ветках) стоит узел относительно тела функции."""
    for s in stmts:
        if target not in list(ast.walk(s)):
            continue
        for child in ast.iter_child_nodes(s):
            if isinstance(child, ast.stmt) and target in list(ast.walk(child)):
                return find_depth([child], target, depth + 1)
        return depth
    return None


def check(path):
    src = open(path, encoding="utf-8").read()
    tree = ast.parse(src, path)
    g = scope_names(tree.body)
    problems = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        local = scope_names(node.body) - declared_globals(node)
        bad = sorted(n for n in (local & g)
                     if first_use_is_load(node.body, n, node.body))
        if bad:
            problems.append((node.name, node.lineno, bad))
    return problems


def main():
    files = sys.argv[1:] or ["game.py"]
    rc = 0
    for f in files:
        for name, line, bad in check(f):
            print("%s:%d: %s() присваивает глобальные имена без global: %s"
                  % (f, line, name, ", ".join(bad)))
            rc = 1
    if rc == 0:
        print("check_locals: чисто")
    return rc


if __name__ == "__main__":
    sys.exit(main())
