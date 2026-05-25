"""
ast_nodes.py – AST node classes for MiniLang.
Each node has a pretty() method for display.
"""


class Node:
    def pretty(self, indent=0):
        raise NotImplementedError


def _ind(indent):
    return "  " * indent


# ── Program / Function ────────────────────────────────────────────────────────

class Program(Node):
    def __init__(self, functions):
        self.functions = functions

    def pretty(self, indent=0):
        lines = [_ind(indent) + "Program"]
        for f in self.functions:
            lines.append(f.pretty(indent + 1))
        return "\n".join(lines)


class FuncDecl(Node):
    def __init__(self, ret_type, name, params, body):
        self.ret_type = ret_type
        self.name     = name
        self.params   = params   # list of (type, name)
        self.body     = body     # Block

    def pretty(self, indent=0):
        params = ", ".join(f"{t} {n}" for t, n in self.params)
        lines  = [_ind(indent) + f"FuncDecl {self.ret_type} {self.name}({params})"]
        lines.append(self.body.pretty(indent + 1))
        return "\n".join(lines)


# ── Statements ────────────────────────────────────────────────────────────────

class Block(Node):
    def __init__(self, stmts):
        self.stmts = stmts

    def pretty(self, indent=0):
        lines = [_ind(indent) + "Block"]
        for s in self.stmts:
            lines.append(s.pretty(indent + 1))
        return "\n".join(lines)


class VarDecl(Node):
    def __init__(self, var_type, name):
        self.var_type = var_type
        self.name     = name

    def pretty(self, indent=0):
        return _ind(indent) + f"VarDecl {self.var_type} {self.name}"


class Assign(Node):
    def __init__(self, name, expr):
        self.name = name
        self.expr = expr

    def pretty(self, indent=0):
        return (_ind(indent) + f"Assign {self.name} =\n"
                + self.expr.pretty(indent + 1))


class IfStmt(Node):
    def __init__(self, cond, then_block, else_block=None):
        self.cond       = cond
        self.then_block = then_block
        self.else_block = else_block

    def pretty(self, indent=0):
        lines = [_ind(indent) + "If"]
        lines.append(_ind(indent + 1) + "Condition:")
        lines.append(self.cond.pretty(indent + 2))
        lines.append(_ind(indent + 1) + "Then:")
        lines.append(self.then_block.pretty(indent + 2))
        if self.else_block:
            lines.append(_ind(indent + 1) + "Else:")
            lines.append(self.else_block.pretty(indent + 2))
        return "\n".join(lines)


class WhileStmt(Node):
    def __init__(self, cond, body):
        self.cond = cond
        self.body = body

    def pretty(self, indent=0):
        lines = [_ind(indent) + "While"]
        lines.append(_ind(indent + 1) + "Condition:")
        lines.append(self.cond.pretty(indent + 2))
        lines.append(_ind(indent + 1) + "Body:")
        lines.append(self.body.pretty(indent + 2))
        return "\n".join(lines)


class ForStmt(Node):
    """for (init; cond; update) { body }"""
    def __init__(self, init, cond, update, body):
        self.init   = init    # Assign node
        self.cond   = cond    # expr
        self.update = update  # Assign node
        self.body   = body    # Block

    def pretty(self, indent=0):
        lines = [_ind(indent) + "For"]
        lines.append(_ind(indent + 1) + "Init:")
        lines.append(self.init.pretty(indent + 2))
        lines.append(_ind(indent + 1) + "Condition:")
        lines.append(self.cond.pretty(indent + 2))
        lines.append(_ind(indent + 1) + "Update:")
        lines.append(self.update.pretty(indent + 2))
        lines.append(_ind(indent + 1) + "Body:")
        lines.append(self.body.pretty(indent + 2))
        return "\n".join(lines)


class ReturnStmt(Node):
    def __init__(self, expr):
        self.expr = expr

    def pretty(self, indent=0):
        lines = [_ind(indent) + "Return"]
        if self.expr:
            lines.append(self.expr.pretty(indent + 1))
        return "\n".join(lines)


class PrintStmt(Node):
    def __init__(self, expr):
        self.expr = expr

    def pretty(self, indent=0):
        return (_ind(indent) + "Print\n" + self.expr.pretty(indent + 1))


class FuncCall(Node):
    """Function call used as a statement: add(x, y);"""
    def __init__(self, name, args):
        self.name = name
        self.args = args   # list of expr

    def pretty(self, indent=0):
        lines = [_ind(indent) + f"FuncCall {self.name}"]
        for a in self.args:
            lines.append(a.pretty(indent + 1))
        return "\n".join(lines)


# ── Expressions ───────────────────────────────────────────────────────────────

class BinOp(Node):
    def __init__(self, op, left, right):
        self.op    = op
        self.left  = left
        self.right = right

    def pretty(self, indent=0):
        return (
            _ind(indent) + f"BinOp({self.op})\n"
            + self.left.pretty(indent + 1) + "\n"
            + self.right.pretty(indent + 1)
        )


class UnaryOp(Node):
    def __init__(self, op, operand):
        self.op      = op
        self.operand = operand

    def pretty(self, indent=0):
        return (_ind(indent) + f"UnaryOp({self.op})\n"
                + self.operand.pretty(indent + 1))


class Num(Node):
    def __init__(self, value):
        self.value = value

    def pretty(self, indent=0):
        return _ind(indent) + f"Num({self.value})"


class Var(Node):
    def __init__(self, name):
        self.name = name

    def pretty(self, indent=0):
        return _ind(indent) + f"Var({self.name})"


class StringLiteral(Node):
    def __init__(self, value):
        self.value = value

    def pretty(self, indent=0):
        return _ind(indent) + f"String({self.value!r})"


class FuncCallExpr(Node):
    """Function call used inside an expression: result = add(x, y);"""
    def __init__(self, name, args):
        self.name = name
        self.args = args

    def pretty(self, indent=0):
        lines = [_ind(indent) + f"FuncCallExpr {self.name}"]
        for a in self.args:
            lines.append(a.pretty(indent + 1))
        return "\n".join(lines)
