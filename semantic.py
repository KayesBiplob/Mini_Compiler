"""
semantic.py – Semantic Analysis phase for MiniLang.

Checks:
  - Variable declared before use
  - Variable not declared twice in same scope
  - Initialized-before-use tracking (warning)
  - Function declared before call
"""

from ast_nodes import (
    Program, FuncDecl, Block, VarDecl, Assign,
    IfStmt, WhileStmt, ForStmt,
    ReturnStmt, PrintStmt, FuncCall, FuncCallExpr,
    BinOp, UnaryOp, Num, Var, StringLiteral
)


class SemanticAnalyzer:
    def __init__(self):
        self.symbol_table: dict = {}   # var name → {type, scope, initialized}
        self.func_table:   dict = {}   # func name → {ret_type, params}
        self._scope = "global"

    def analyze(self, node):
        # First pass: register all function names so forward calls work
        if isinstance(node, Program):
            for f in node.functions:
                self.func_table[f.name] = {
                    "ret_type": f.ret_type,
                    "params":   f.params,
                }
        self._visit(node)

    # ── dispatch ──────────────────────────────────────────────────────────────

    def _visit(self, node):
        method  = "_visit_" + type(node).__name__
        visitor = getattr(self, method, self._generic_visit)
        return visitor(node)

    def _generic_visit(self, node):
        pass

    # ── visitors ──────────────────────────────────────────────────────────────

    def _visit_Program(self, node: Program):
        for func in node.functions:
            self._visit(func)

    def _visit_FuncDecl(self, node: FuncDecl):
        self._scope = node.name
        for ptype, pname in node.params:
            self._declare(pname, ptype, initialized=True)
        self._visit(node.body)
        self._scope = "global"

    def _visit_Block(self, node: Block):
        for stmt in node.stmts:
            self._visit(stmt)

    def _visit_VarDecl(self, node: VarDecl):
        self._declare(node.name, node.var_type, initialized=False)

    def _visit_Assign(self, node: Assign):
        self._visit(node.expr)
        if node.name not in self.symbol_table:
            raise NameError(
                f"Assignment to undeclared variable '{node.name}'"
            )
        self.symbol_table[node.name]["initialized"] = True

    def _visit_IfStmt(self, node: IfStmt):
        self._visit(node.cond)
        self._visit(node.then_block)
        if node.else_block:
            self._visit(node.else_block)

    def _visit_WhileStmt(self, node: WhileStmt):
        self._visit(node.cond)
        self._visit(node.body)

    def _visit_ForStmt(self, node: ForStmt):
        self._visit(node.init)
        self._visit(node.cond)
        self._visit(node.body)
        self._visit(node.update)

    def _visit_ReturnStmt(self, node: ReturnStmt):
        if node.expr:
            self._visit(node.expr)

    def _visit_PrintStmt(self, node: PrintStmt):
        self._visit(node.expr)

    def _visit_FuncCall(self, node: FuncCall):
        if node.name not in self.func_table:
            raise NameError(f"Call to undeclared function '{node.name}'")
        for arg in node.args:
            self._visit(arg)

    def _visit_FuncCallExpr(self, node: FuncCallExpr):
        if node.name not in self.func_table:
            raise NameError(f"Call to undeclared function '{node.name}'")
        for arg in node.args:
            self._visit(arg)

    def _visit_BinOp(self, node: BinOp):
        self._visit(node.left)
        self._visit(node.right)

    def _visit_UnaryOp(self, node: UnaryOp):
        self._visit(node.operand)

    def _visit_Var(self, node: Var):
        if node.name not in self.symbol_table:
            raise NameError(f"Use of undeclared variable '{node.name}'")
        info = self.symbol_table[node.name]
        if not info["initialized"]:
            print(f"  [WARN] Variable '{node.name}' may be used before initialization.")

    def _visit_Num(self, node: Num):           pass
    def _visit_StringLiteral(self, node):      pass

    # ── helpers ───────────────────────────────────────────────────────────────

    def _declare(self, name: str, var_type: str, initialized: bool):
        if name in self.symbol_table:
            raise NameError(
                f"Variable '{name}' already declared in scope '{self._scope}'"
            )
        self.symbol_table[name] = {
            "type":        var_type,
            "scope":       self._scope,
            "initialized": initialized,
        }
