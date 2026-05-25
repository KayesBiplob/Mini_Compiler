"""
main.py – MiniLang Compiler GUI  (with line numbers + Error Notification Badge)
Run:  python main.py
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import io, sys, re

from lexer    import Lexer
from parser_  import Parser
from semantic import SemanticAnalyzer
from codegen  import IntermediateCodeGen, Optimizer, AssemblyGen
import io, sys, re, winsound, threading

# ── colour palette ─────────────────────────────────────────────────────────
BG          = "#1e1e2e"
BG2         = "#2a2a3d"
BG_LNUM     = "#181825"
FG_LNUM     = "#555575"
ACCENT      = "#7c6af7"
ACCENT2     = "#50fa7b"
ACCENT_ERR  = "#ff5555"
ACCENT_WARN = "#ffb86c"
FG          = "#cdd6f4"
FG2         = "#a6adc8"
FONT_CODE   = ("Consolas", 11)
FONT_LNUM   = ("Consolas", 11)
FONT_UI     = ("Segoe UI", 10)
FONT_TITLE  = ("Segoe UI", 13, "bold")

KEYWORDS_LIST = ("int","float","void","string","if","else",
                 "while","for","return","print")

# ── Error type definitions ─────────────────────────────────────────────────
#    Each entry: (tag_in_message, emoji, label, badge_bg, badge_fg)
ERROR_TYPES = {
    "LEXER":    ("LEXER ERROR",    "🔴", "Lexer Error",    "#ff5555", "#fff"),
    "PARSER":   ("PARSER ERROR",   "🟠", "Parser Error",   "#ffb86c", "#1e1e2e"),
    "SEMANTIC": ("SEMANTIC ERROR", "🟡", "Semantic Error", "#f1fa8c", "#1e1e2e"),
}

DEMO = """\
int add(int a, int b) {
    int result;
    result = a + b;
    return result;
}

int main() {
    int x;
    int y;
    int sum;
    x = 10;
    y = 20 + 5;
    sum = add(x, y);
    print(sum);
    if (sum > 30) {
        sum = sum - 1;
    } else {
        sum = sum + 1;
    }
    int i;
    for (i = 0; i < 4; i = i + 1) {
        print(i);
    }
    return sum;
}
"""


# ══════════════════════════════════════════════════════════════════════════════
# LineNumberedEditor
# ══════════════════════════════════════════════════════════════════════════════

class LineNumberedEditor(tk.Frame):
    def __init__(self, master, **kw):
        super().__init__(master, bg=BG2)

        self._gutter = tk.Canvas(
            self, width=46, bg=BG_LNUM,
            highlightthickness=0, bd=0
        )
        self._gutter.pack(side="left", fill="y")
        tk.Frame(self, width=1, bg="#333355").pack(side="left", fill="y")

        self._vsb = tk.Scrollbar(self, orient="vertical")
        self._vsb.pack(side="right", fill="y")
        self._hsb = tk.Scrollbar(self, orient="horizontal")
        self._hsb.pack(side="bottom", fill="x")

        self.text = tk.Text(
            self,
            bg=BG2, fg=FG,
            insertbackground=ACCENT,
            font=FONT_CODE,
            relief="flat", bd=0,
            selectbackground=ACCENT,
            wrap="none",
            undo=True,
            yscrollcommand=self._on_text_scroll,
            xscrollcommand=self._hsb.set,
            **kw
        )
        self.text.pack(side="left", fill="both", expand=True)

        self._vsb.config(command=self._on_scrollbar)
        self._hsb.config(command=self.text.xview)

        self.text.bind("<KeyRelease>",    self._on_change)
        self.text.bind("<MouseWheel>",    self._on_change)
        self.text.bind("<Button-4>",      self._on_change)
        self.text.bind("<Button-5>",      self._on_change)
        self.text.bind("<Configure>",     self._on_change)
        self._gutter.bind("<MouseWheel>", lambda e: self.text.event_generate("<MouseWheel>", delta=e.delta))

        self._update_gutter()

    def _on_text_scroll(self, first, last):
        self._vsb.set(first, last)
        self._update_gutter()

    def _on_scrollbar(self, *args):
        self.text.yview(*args)
        self._update_gutter()

    def _on_change(self, event=None):
        self._update_gutter()
        self._highlight_keywords()

    def _update_gutter(self):
        self._gutter.delete("all")
        self._gutter.configure(bg=BG_LNUM)
        i = self.text.index("@0,0")
        while True:
            dline = self.text.dlineinfo(i)
            if dline is None:
                break
            y      = dline[1]
            lineno = int(i.split(".")[0])
            self._gutter.create_text(
                40, y + 1, anchor="ne",
                text=str(lineno), fill=FG_LNUM, font=FONT_LNUM
            )
            next_i = self.text.index(f"{i}+1line")
            if next_i == i:
                break
            i = next_i

    def _highlight_keywords(self):
        self.text.tag_remove("kw",  "1.0", "end")
        self.text.tag_remove("num", "1.0", "end")
        self.text.tag_remove("cmt", "1.0", "end")
        self.text.tag_remove("str", "1.0", "end")
        self.text.tag_config("kw",  foreground="#bd93f9")
        self.text.tag_config("num", foreground="#f1fa8c")
        self.text.tag_config("cmt", foreground="#6272a4", font=("Consolas", 11, "italic"))
        self.text.tag_config("str", foreground="#f1fa8c")

        content = self.text.get("1.0", "end")
        for kw in KEYWORDS_LIST:
            for m in re.finditer(rf"\b{kw}\b", content):
                self.text.tag_add("kw", f"1.0+{m.start()}c", f"1.0+{m.end()}c")
        for m in re.finditer(r"\b\d+(\.\d+)?\b", content):
            self.text.tag_add("num", f"1.0+{m.start()}c", f"1.0+{m.end()}c")
        for m in re.finditer(r'"[^"]*"', content):
            self.text.tag_add("str", f"1.0+{m.start()}c", f"1.0+{m.end()}c")
        for m in re.finditer(r"//[^\n]*", content):
            self.text.tag_add("cmt", f"1.0+{m.start()}c", f"1.0+{m.end()}c")

    def get(self, *args):    return self.text.get(*args)
    def insert(self, *args): self.text.insert(*args); self._on_change()
    def delete(self, *args): self.text.delete(*args); self._on_change()
    def bind(self, seq, func, add=None): self.text.bind(seq, func, add)


# ══════════════════════════════════════════════════════════════════════════════
# ErrorBadge  –  the clickable notification pill
# ══════════════════════════════════════════════════════════════════════════════

class ErrorBadge(tk.Frame):
    """
    A pulsing emoji + label badge that appears when an error occurs.
    Clicking it jumps straight to the Errors tab and then dismisses itself.
    """
    def __init__(self, master, emoji, label, bg, fg, on_click, **kw):
        super().__init__(master, bg=bg, cursor="hand2",
                         padx=10, pady=4, **kw)

        self._on_click = on_click
        self._bg       = bg

        # left emoji
        self._emoji_lbl = tk.Label(
            self, text=emoji, bg=bg, fg=fg,
            font=("Segoe UI Emoji", 16)
        )
        self._emoji_lbl.pack(side="left")

        # text
        tk.Label(
            self, text=label, bg=bg, fg=fg,
            font=("Segoe UI", 10, "bold")
        ).pack(side="left", padx=(4, 0))

        # dismiss × button
        tk.Label(
            self, text="  ×", bg=bg, fg=fg,
            font=("Segoe UI", 12, "bold"), cursor="hand2"
        ).pack(side="left", padx=(6, 0))

        # bind clicks on every child
        for w in (self, self._emoji_lbl) + tuple(self.winfo_children()):
            w.bind("<Button-1>", self._click)

        # start pulse animation
        self._pulse = True
        self._orig_bg = bg
        self._dim_bg  = self._darken(bg)
        self._animate()

    def _darken(self, hex_color):
        """Return a slightly darker version of a hex colour."""
        hex_color = hex_color.lstrip("#")
        r, g, b = (int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        r, g, b = max(0, r-30), max(0, g-30), max(0, b-30)
        return f"#{r:02x}{g:02x}{b:02x}"

    def _animate(self):
        if not self._pulse:
            return
        current = self.cget("bg")
        next_bg = self._dim_bg if current == self._orig_bg else self._orig_bg
        self.config(bg=next_bg)
        for w in self.winfo_children():
            try: w.config(bg=next_bg)
            except: pass
        self.after(600, self._animate)

    def _click(self, event=None):
        self._pulse = False
        self._on_click()
        self.destroy()


# ══════════════════════════════════════════════════════════════════════════════
# Main GUI
# ══════════════════════════════════════════════════════════════════════════════

class CompilerGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("MiniLang Compiler")
        self.root.configure(bg=BG)
        self.root.geometry("1260x740")
        self.root.minsize(900, 600)

        self._build_menu()
        self._build_layout()
        self._insert_demo()

    # ── menu ──────────────────────────────────────────────────────────────

    def _build_menu(self):
        mb = tk.Menu(self.root, bg=BG2, fg=FG,
                     activebackground=ACCENT, activeforeground="white",
                     relief="flat")
        self.root.config(menu=mb)
        fm = tk.Menu(mb, tearoff=0, bg=BG2, fg=FG,
                     activebackground=ACCENT, activeforeground="white")
        fm.add_command(label="New",       command=self._clear_editor)
        fm.add_command(label="Load Demo", command=self._insert_demo)
        fm.add_separator()
        fm.add_command(label="Exit",      command=self.root.quit)
        mb.add_cascade(label="File", menu=fm)
        mb.add_command(label="▶  Compile", command=self._compile)

    # ── layout ────────────────────────────────────────────────────────────

    def _build_layout(self):
        # title bar
        tb = tk.Frame(self.root, bg=ACCENT, height=36)
        tb.pack(fill="x")
        tk.Label(tb, text="  ⚙  MiniLang Compiler  v2.0",
                 bg=ACCENT, fg="white", font=FONT_TITLE,
                 anchor="w").pack(side="left", padx=8)
        tk.Label(tb, text="CSE 430 – Compiler Design Lab",
                 bg=ACCENT, fg="#ddd", font=FONT_UI).pack(side="right", padx=12)

        # ── notification bar (badges appear here) ──────────────────────────
        self._notif_bar = tk.Frame(self.root, bg=BG, height=0)
        self._notif_bar.pack(fill="x", padx=6)
        # keeps track of active badges so we don't stack duplicates
        self._active_badges: dict = {}

        # paned
        pane = tk.PanedWindow(self.root, orient="horizontal",
                              bg=BG, sashwidth=6, sashrelief="flat")
        pane.pack(fill="both", expand=True, padx=6, pady=6)

        # ── LEFT ──────────────────────────────────────────────────────────
        left = tk.Frame(pane, bg=BG)
        pane.add(left, minsize=340, width=450)

        tk.Label(left, text="📝  Source Code  (MiniLang)",
                 bg=BG, fg=FG2, font=FONT_UI, anchor="w").pack(fill="x", padx=4, pady=(2, 0))

        self.editor = LineNumberedEditor(left)
        self.editor.pack(fill="both", expand=True, padx=4, pady=4)

        btn_row = tk.Frame(left, bg=BG)
        btn_row.pack(fill="x", padx=4, pady=(0, 4))

        tk.Button(btn_row, text="▶  COMPILE", command=self._compile,
                  bg=ACCENT, fg="white", font=("Segoe UI", 11, "bold"),
                  relief="flat", padx=16, pady=6, cursor="hand2",
                  activebackground="#6a5ae0",
                  activeforeground="white").pack(side="left", padx=(0, 6))
        tk.Button(btn_row, text="🗑  Clear", command=self._clear_editor,
                  bg=BG2, fg=FG2, font=FONT_UI, relief="flat",
                  padx=10, pady=6, cursor="hand2").pack(side="left")
        tk.Button(btn_row, text="📄  Demo", command=self._insert_demo,
                  bg=BG2, fg=FG2, font=FONT_UI, relief="flat",
                  padx=10, pady=6, cursor="hand2").pack(side="left", padx=6)

        self._status = tk.Label(left, text="Ready.", bg=BG,
                                fg=FG2, font=FONT_UI, anchor="w")
        self._status.pack(fill="x", padx=6)

        # ── RIGHT ─────────────────────────────────────────────────────────
        right = tk.Frame(pane, bg=BG)
        pane.add(right, minsize=360)

        tk.Label(right, text="📊  Compiler Output",
                 bg=BG, fg=FG2, font=FONT_UI, anchor="w").pack(fill="x", padx=4, pady=(2, 0))

        style = ttk.Style()
        style.theme_use("default")
        style.configure("Dark.TNotebook",
                        background=BG, borderwidth=0, tabmargins=0)
        style.configure("Dark.TNotebook.Tab",
                        background=BG2, foreground=FG2,
                        font=FONT_UI, padding=[10, 4])
        style.map("Dark.TNotebook.Tab",
                  background=[("selected", ACCENT)],
                  foreground=[("selected", "white")])

        self.notebook = ttk.Notebook(right, style="Dark.TNotebook")
        self.notebook.pack(fill="both", expand=True, padx=4, pady=4)

        tab_defs = [
            ("🔤 Tokens",       "tokens"),
            ("🌳 AST",          "ast"),
            ("📋 Symbol Table", "symtab"),
            ("📝 TAC",          "tac"),
            ("⚡ Optimized",    "opt"),
            ("🖥️ Assembly",     "asm"),
            ("❌ Errors",       "errors"),
        ]
        self._tabs: dict     = {}
        self._tab_index: dict = {}  # key → notebook tab index
        for idx, (label, key) in enumerate(tab_defs):
            frame = tk.Frame(self.notebook, bg=BG2)
            self.notebook.add(frame, text=label)
            w = scrolledtext.ScrolledText(
                frame, bg=BG2, fg=FG, font=FONT_CODE,
                relief="flat", bd=0,
                selectbackground=ACCENT, state="disabled"
            )
            w.pack(fill="both", expand=True)
            self._tabs[key]      = w
            self._tab_index[key] = idx

    # ── notification badge helpers ─────────────────────────────────────────

    def _show_badge(self, error_key: str):
        """Show a pulsing error badge in the notification bar."""
        if error_key in self._active_badges:
            return  # already visible

        cfg = ERROR_TYPES[error_key]
        _, emoji, label, bg, fg = cfg

        def on_click():
            # jump to Errors tab
            self.notebook.select(self._tab_index["errors"])
            # remove from tracking
            self._active_badges.pop(error_key, None)
            # hide bar if no more badges
            if not self._active_badges:
                self._notif_bar.configure(height=0)

        badge = ErrorBadge(
            self._notif_bar,
            emoji=emoji, label=label,
            bg=bg, fg=fg,
            on_click=on_click
        )
        badge.pack(side="left", padx=(0, 6), pady=4)
        self._active_badges[error_key] = badge

        # make bar visible
        self._notif_bar.configure(height=36)

    def _clear_badges(self):
        """Remove all notification badges (called on new compile)."""
        for badge in list(self._active_badges.values()):
            try: badge.destroy()
            except: pass
        self._active_badges.clear()
        self._notif_bar.configure(height=0)

    # ── tab write helpers ──────────────────────────────────────────────────

    def _write(self, key, text, color=FG):
        w = self._tabs[key]
        w.configure(state="normal")
        w.delete("1.0", "end")
        w.insert("end", text)
        w.tag_add("c", "1.0", "end")
        w.tag_config("c", foreground=color)
        w.configure(state="disabled")

    def _clear_all_tabs(self):
        for w in self._tabs.values():
            w.configure(state="normal")
            w.delete("1.0", "end")
            w.configure(state="disabled")

    def _set_status(self, msg, ok=True):
        self._status.config(text=msg, fg=ACCENT2 if ok else ACCENT_ERR)

    def _clear_editor(self):
        self.editor.delete("1.0", "end")

    def _insert_demo(self):
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", DEMO)

    # ── COMPILE ───────────────────────────────────────────────────────────

    def _compile(self):
        source = self.editor.get("1.0", "end").strip()
        if not source:
            messagebox.showwarning("Empty", "Please enter some source code first.")
            return

        self._clear_all_tabs()
        self._clear_badges()          # ← wipe any old badges
        self._set_status("Compiling…")
        self.root.update()

        # ── Phase 1 – Lexer ───────────────────────────────────────────────
        try:
            tokens = Lexer(source).tokenize()
        except SyntaxError as e:
            self._show_errors([f"[LEXER ERROR]\n{e}"], "LEXER")
            return

        lines  = [f"{'#':<5} {'TYPE':<15} {'VALUE':<22} LINE\n"]
        lines += ["─" * 52 + "\n"]
        for i, t in enumerate(tokens):
            if t.type == "EOF": continue
            lines.append(f"{i+1:<5} {t.type:<15} {repr(t.value):<22} {t.line}\n")
        lines.append(f"\n✔  Total tokens: {len(tokens)-1}")
        self._write("tokens", "".join(lines))

        # ── Phase 2 – Parser ──────────────────────────────────────────────
        try:
            ast = Parser(tokens).parse()
        except SyntaxError as e:
            self._show_errors([f"[PARSER ERROR]\n{e}"], "PARSER")
            return
        self._write("ast", ast.pretty(), "#8be9fd")

        # ── Phase 3 – Semantic ────────────────────────────────────────────
        try:
            old = sys.stdout; sys.stdout = buf = io.StringIO()
            sem = SemanticAnalyzer()
            sem.analyze(ast)
            sys.stdout = old
            warns = buf.getvalue().strip().splitlines()
        except Exception as e:
            sys.stdout = old
            self._show_errors([f"[SEMANTIC ERROR]\n{e}"], "SEMANTIC")
            return

        lines  = [f"{'NAME':<15} {'TYPE':<10} {'SCOPE':<14} INITIALIZED\n"]
        lines += ["─" * 55 + "\n"]
        for name, info in sem.symbol_table.items():
            lines.append(
                f"{name:<15} {info['type']:<10} {info['scope']:<14} {info['initialized']}\n"
            )
        if sem.func_table:
            lines.append("\n── Functions ──\n")
            lines.append(f"{'NAME':<15} {'RETURN TYPE':<12} PARAMS\n")
            lines.append("─" * 45 + "\n")
            for fname, finfo in sem.func_table.items():
                params = ", ".join(f"{t} {n}" for t, n in finfo["params"])
                lines.append(f"{fname:<15} {finfo['ret_type']:<12} {params or '(none)'}\n")
        if warns:
            lines.append("\n⚠  Warnings:\n")
            for w in warns: lines.append(f"  {w}\n")
        else:
            lines.append("\n✔  No semantic errors.")
        self._write("symtab", "".join(lines))

        # ── Phase 4 – TAC ─────────────────────────────────────────────────
        ir = IntermediateCodeGen().generate(ast)
        self._write("tac", "\n".join(f"{i:3d}:  {l}" for i, l in enumerate(ir)))

        # ── Phase 5 – Optimizer ───────────────────────────────────────────
        opt_ir = Optimizer().optimize(ir)
        w = self._tabs["opt"]
        w.configure(state="normal"); w.delete("1.0", "end")
        folded = sum(1 for l in opt_ir if "; folded" in l)
        summary = (f"Before: {len(ir)} instructions  →  After: {len(opt_ir)}"
                   f"  ({folded} constant(s) folded)\n" + "─"*55 + "\n")
        w.insert("end", summary)
        w.tag_add("s","1.0","3.0"); w.tag_config("s", foreground=ACCENT2)
        for i, line in enumerate(opt_ir):
            color = ACCENT_WARN if "; folded" in line else FG
            start = w.index("end-1c")
            w.insert("end", f"{i:3d}:  {line}\n")
            tag = f"t{i}"
            w.tag_add(tag, start, "end-1c")
            w.tag_config(tag, foreground=color)
        w.configure(state="disabled")

        # ── Phase 6 – Assembly ────────────────────────────────────────────
        asm = AssemblyGen().generate(opt_ir)
        w = self._tabs["asm"]
        w.configure(state="normal"); w.delete("1.0", "end")
        for line in asm:
            start = w.index("end-1c")
            w.insert("end", line + "\n")
            tag = f"a{id(line)}"
            if re.match(r"^\w+:", line.strip()):
                color = ACCENT2
            elif line.strip().startswith(";"):
                color = "#6272a4"
            elif re.match(r"^\s*\.[A-Z]", line):
                color = "#ff79c6"
            else:
                color = FG
            w.tag_add(tag, start, "end-1c")
            w.tag_config(tag, foreground=color)
        w.configure(state="disabled")

        self._write("errors", "✔  No errors. Compilation successful!", ACCENT2)
        self.notebook.select(0)
        self._set_status("✔  Compilation successful!", ok=True)

    def _show_errors(self, errors, error_key: str):
        """Write errors to the Errors tab AND show a notification badge."""
        self._write("errors", "\n\n".join(errors), ACCENT_ERR)
        # auto-select errors tab
        for i in range(self.notebook.index("end")):
            if "Error" in self.notebook.tab(i, "text"):
                self.notebook.select(i)
                break
        self._set_status(f"✘  {errors[0].splitlines()[0]}", ok=False)
        # show the badge
        self._show_badge(error_key)
        threading.Thread(
        target=lambda: winsound.Beep(880, 5000),
        daemon=True
    ).start()


# ── entry point ───────────────────────────────────────────────────────────

def main():
    root = tk.Tk()
    CompilerGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()