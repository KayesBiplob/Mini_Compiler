"""
codegen.py – Phases 4, 5, 6 for MiniLang.

Phase 4 – IntermediateCodeGen : AST  →  Three-Address Code (TAC)
Phase 5 – Optimizer           : TAC  →  Optimized TAC  (Constant Folding)
Phase 6 – AssemblyGen         : TAC  →  Pseudo x86 Assembly
"""

import re
import operator

from ast_nodes import (
    Program, FuncDecl, Block, VarDecl, Assign,
    IfStmt, WhileStmt, ForStmt,
    ReturnStmt, PrintStmt, FuncCall, FuncCallExpr,
    BinOp, UnaryOp, Num, Var, StringLiteral
)


# ══════════════════════════════════════════════════════════════════════════════
# Phase 4 – Three-Address Code
# ══════════════════════════════════════════════════════════════════════════════

class IntermediateCodeGen:
    def __init__(self):
        self._temp_count  = 0
        self._label_count = 0
        self.instructions: list = []

    def _new_temp(self) -> str:
        self._temp_count += 1
        return f"t{self._temp_count}"

    def _new_label(self) -> str:
        self._label_count += 1
        return f"L{self._label_count}"

    def emit(self, instr: str):
        self.instructions.append(instr)

    def generate(self, node) -> list:
        self._visit(node)
        return self.instructions

    def _visit(self, node) -> str:
        method  = "_visit_" + type(node).__name__
        visitor = getattr(self, method, lambda n: None)
        return visitor(node)

    # ── visitors ──────────────────────────────────────────────────────────────

    def _visit_Program(self, node):
        for func in node.functions:
            self._visit(func)

    def _visit_FuncDecl(self, node):
        self.emit(f"FUNC_BEGIN {node.name}")
        for _, pname in node.params:
            self.emit(f"PARAM {pname}")
        self._visit(node.body)
        self.emit(f"FUNC_END {node.name}")

    def _visit_Block(self, node):
        for stmt in node.stmts:
            self._visit(stmt)

    def _visit_VarDecl(self, node):
        self.emit(f"DECL {node.var_type} {node.name}")

    def _visit_Assign(self, node):
        src = self._visit(node.expr)
        self.emit(f"{node.name} = {src}")

    def _visit_IfStmt(self, node):
        cond       = self._visit(node.cond)
        else_label = self._new_label()
        end_label  = self._new_label()
        self.emit(f"IF_FALSE {cond} GOTO {else_label}")
        self._visit(node.then_block)
        self.emit(f"GOTO {end_label}")
        self.emit(f"LABEL {else_label}")
        if node.else_block:
            self._visit(node.else_block)
        self.emit(f"LABEL {end_label}")

    def _visit_WhileStmt(self, node):
        start_label = self._new_label()
        end_label   = self._new_label()
        self.emit(f"LABEL {start_label}")
        cond = self._visit(node.cond)
        self.emit(f"IF_FALSE {cond} GOTO {end_label}")
        self._visit(node.body)
        self.emit(f"GOTO {start_label}")
        self.emit(f"LABEL {end_label}")

    def _visit_ForStmt(self, node):
        """
        for (init; cond; update) body
        →
          init
        L_start:
          t = cond
          IF_FALSE t GOTO L_end
          body
          update
          GOTO L_start
        L_end:
        """
        self._visit(node.init)
        start_label = self._new_label()
        end_label   = self._new_label()
        self.emit(f"LABEL {start_label}")
        cond = self._visit(node.cond)
        self.emit(f"IF_FALSE {cond} GOTO {end_label}")
        self._visit(node.body)
        self._visit(node.update)
        self.emit(f"GOTO {start_label}")
        self.emit(f"LABEL {end_label}")

    def _visit_ReturnStmt(self, node):
        if node.expr:
            val = self._visit(node.expr)
            self.emit(f"RETURN {val}")
        else:
            self.emit("RETURN")

    def _visit_PrintStmt(self, node):
        val = self._visit(node.expr)
        self.emit(f"PRINT {val}")

    def _visit_FuncCall(self, node):
        for arg in node.args:
            a = self._visit(arg)
            self.emit(f"ARG {a}")
        self.emit(f"CALL {node.name} {len(node.args)}")

    def _visit_FuncCallExpr(self, node) -> str:
        for arg in node.args:
            a = self._visit(arg)
            self.emit(f"ARG {a}")
        tmp = self._new_temp()
        self.emit(f"{tmp} = CALL {node.name} {len(node.args)}")
        return tmp

    def _visit_BinOp(self, node) -> str:
        left  = self._visit(node.left)
        right = self._visit(node.right)
        tmp   = self._new_temp()
        self.emit(f"{tmp} = {left} {node.op} {right}")
        return tmp

    def _visit_UnaryOp(self, node) -> str:
        operand = self._visit(node.operand)
        tmp     = self._new_temp()
        self.emit(f"{tmp} = {node.op}{operand}")
        return tmp

    def _visit_Num(self, node) -> str:
        return str(node.value)

    def _visit_Var(self, node) -> str:
        return node.name

    def _visit_StringLiteral(self, node) -> str:
        return node.value


# ══════════════════════════════════════════════════════════════════════════════
# Phase 5 – Optimizer  ★ Constant Folding + Copy Propagation ★
# ══════════════════════════════════════════════════════════════════════════════

_ARITH_OPS   = {"+": operator.add, "-": operator.sub,
                "*": operator.mul, "/": operator.truediv, "%": operator.mod}
_COMPARE_OPS = {"<": operator.lt,  ">": operator.gt,
                "<=": operator.le, ">=": operator.ge,
                "==": operator.eq, "!=": operator.ne}

_BINOP_RE = re.compile(
    r"^(\w+)\s*=\s*(-?\d+(?:\.\d+)?)\s*"
    r"([+\-*/%]|<=|>=|==|!=|<|>)\s*(-?\d+(?:\.\d+)?)$"
)
_COPY_RE = re.compile(r"^(\w+)\s*=\s*(-?\d+(?:\.\d+)?)$")


def _try_num(s: str):
    try:    return int(s)
    except: pass
    try:    return float(s)
    except: pass
    return None


class Optimizer:
    def optimize(self, instructions: list) -> list:
        const_map: dict = {}
        result = []

        for instr in instructions:
            instr = self._substitute(instr, const_map)

            m = _BINOP_RE.match(instr)
            if m:
                dest, left, op, right = m.group(1), m.group(2), m.group(3), m.group(4)
                lv, rv = _try_num(left), _try_num(right)
                if lv is not None and rv is not None:
                    try:
                        if op in _ARITH_OPS:
                            val = _ARITH_OPS[op](lv, rv)
                            val = int(val) if isinstance(val, float) and val.is_integer() else val
                        else:
                            val = int(_COMPARE_OPS[op](lv, rv))
                        folded = f"{dest} = {val}"
                        const_map[dest] = str(val)
                        result.append(f"{folded}  ; folded from: {instr.strip()}")
                        continue
                    except ZeroDivisionError:
                        pass

            mc = _COPY_RE.match(instr)
            if mc:
                const_map[mc.group(1)] = mc.group(2)
            else:
                dm = re.match(r"^(\w+)\s*=", instr)
                if dm:
                    const_map.pop(dm.group(1), None)

            result.append(instr)

        return result

    def _substitute(self, instr: str, const_map: dict) -> str:
        if "=" not in instr or instr.startswith("LABEL") or instr.startswith("FUNC"):
            return instr
        lhs, rhs = instr.split("=", 1)
        for var, val in const_map.items():
            rhs = re.sub(rf"\b{re.escape(var)}\b", val, rhs)
        return lhs + "=" + rhs


# ══════════════════════════════════════════════════════════════════════════════
# Phase 6 – Assembly Code Generation (pseudo x86)
# ══════════════════════════════════════════════════════════════════════════════

class AssemblyGen:
    def __init__(self):
        self._reg_pool  = ["EBX", "ECX", "EDX", "ESI", "EDI"]
        self._reg_map:  dict = {}
        self._used_regs: list = []

    def generate(self, instructions: list) -> list:
        asm = ["; ── Generated Assembly (pseudo-x86) ──"]
        for instr in instructions:
            asm += self._translate(instr)
        return asm

    def _alloc(self, name: str) -> str:
        if name in self._reg_map:
            return self._reg_map[name]
        if self._reg_pool:
            reg = self._reg_pool.pop(0)
            self._used_regs.append(reg)
            self._reg_map[name] = reg
            return reg
        mem = f"[{name}]"
        self._reg_map[name] = mem
        return mem

    def _loc(self, name: str) -> str:
        if name in self._reg_map:
            return self._reg_map[name]
        if _try_num(name) is not None:
            return name
        return f"[{name}]"

    def _translate(self, instr: str) -> list:
        instr_clean = instr.split(";")[0].strip()
        if not instr_clean:
            return []

        if instr_clean.startswith("FUNC_BEGIN"):
            fname = instr_clean.split()[1]
            return [f"\n{fname}:", "  PUSH EBP", "  MOV  EBP, ESP"]

        if instr_clean.startswith("FUNC_END"):
            return ["  POP  EBP", "  RET"]

        if instr_clean.startswith("DECL"):
            parts = instr_clean.split()
            self._alloc(parts[2])
            return [f"  ; DECL {parts[1]} {parts[2]}"]

        if instr_clean.startswith("PARAM"):
            pname = instr_clean.split()[1]
            reg   = self._alloc(pname)
            return [f"  ; PARAM {pname} -> {reg}"]

        if instr_clean.startswith("LABEL"):
            return [f".{instr_clean.split()[1]}:"]

        if instr_clean.startswith("GOTO"):
            return [f"  JMP  .{instr_clean.split()[1]}"]

        if instr_clean.startswith("IF_FALSE"):
            parts = instr_clean.split()   # IF_FALSE cond GOTO label
            cond, label = parts[1], parts[3]
            reg = self._loc(cond)
            return [f"  CMP  {reg}, 0", f"  JE   .{label}"]

        if instr_clean.startswith("PRINT"):
            val = instr_clean.split(None, 1)[1]
            loc = self._loc(val)
            return [f"  PUSH {loc}", "  CALL print_int", "  ADD  ESP, 4"]

        if instr_clean.startswith("ARG"):
            val = instr_clean.split()[1]
            return [f"  PUSH {self._loc(val)}"]

        if instr_clean.startswith("CALL") and "=" not in instr_clean:
            parts  = instr_clean.split()
            fname  = parts[1]
            nargs  = parts[2] if len(parts) > 2 else "0"
            offset = int(nargs) * 4
            return [f"  CALL {fname}", f"  ADD  ESP, {offset}"]

        if instr_clean.startswith("RETURN"):
            parts = instr_clean.split()
            if len(parts) > 1:
                val_loc = self._loc(parts[1])
                return [f"  MOV  EAX, {val_loc}", "  POP  EBP", "  RET"]
            return ["  POP  EBP", "  RET"]

        # Assignment with function call:  dest = CALL fname n
        call_m = re.match(r"^(\w+)\s*=\s*CALL\s+(\w+)\s+(\d+)$", instr_clean)
        if call_m:
            dest, fname, nargs = call_m.group(1), call_m.group(2), call_m.group(3)
            dest_reg = self._alloc(dest)
            offset   = int(nargs) * 4
            return [f"  CALL {fname}", f"  ADD  ESP, {offset}",
                    f"  MOV  {dest_reg}, EAX"]

        # Generic assignment:  dest = lhs op rhs  |  dest = -val  |  dest = val
        if "=" in instr_clean:
            lhs_full, rhs_full = instr_clean.split("=", 1)
            dest     = lhs_full.strip()
            rhs      = rhs_full.strip()
            dest_reg = self._alloc(dest)

            bin_m = re.match(r"^(\S+)\s*([+\-*/%]|<=|>=|==|!=|<|>)\s*(\S+)$", rhs)
            if bin_m:
                a, op, b  = bin_m.group(1), bin_m.group(2), bin_m.group(3)
                a_loc, b_loc = self._loc(a), self._loc(b)
                asm_op = {"+": "ADD", "-": "SUB", "*": "IMUL", "/": "IDIV",
                          "<": "SETL", ">": "SETG", "<=": "SETLE",
                          ">=": "SETGE", "==": "SETE", "!=": "SETNE"}.get(op, "???")
                if op in ("+", "-", "*"):
                    return [f"  MOV  EAX, {a_loc}",
                            f"  {asm_op:<4} EAX, {b_loc}",
                            f"  MOV  {dest_reg}, EAX"]
                if op == "/":
                    return [f"  MOV  EAX, {a_loc}", "  CDQ",
                            f"  IDIV {b_loc}", f"  MOV  {dest_reg}, EAX"]
                return [f"  CMP  {a_loc}, {b_loc}",
                        f"  {asm_op} AL",
                        f"  MOVZX {dest_reg}, AL"]

            un_m = re.match(r"^-(\S+)$", rhs)
            if un_m:
                operand = self._loc(un_m.group(1))
                return [f"  MOV  EAX, {operand}", "  NEG  EAX",
                        f"  MOV  {dest_reg}, EAX"]

            src_loc = self._loc(rhs)
            return [f"  MOV  {dest_reg}, {src_loc}"]

        return [f"  ; {instr_clean}"]
