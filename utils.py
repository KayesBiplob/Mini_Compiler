"""utils.py – pretty-print helpers for the MiniLang compiler."""


def print_banner(title: str) -> None:
    line = "═" * 60
    print(f"\n{line}")
    pad = (60 - len(title)) // 2
    print(" " * pad + title)
    print(f"{line}\n")


def print_phase(num: int, name: str) -> None:
    print(f"\n{'─'*60}")
    print(f"  Phase {num}: {name}")
    print(f"{'─'*60}")


def print_table(headers: list, rows: list) -> None:
    if not rows:
        print("  (empty)")
        return
    widths = [max(len(h), max((len(r[i]) for r in rows), default=0))
              for i, h in enumerate(headers)]
    sep = "  +" + "+".join("-" * (w + 2) for w in widths) + "+"
    def fmt_row(r):
        return "  |" + "|".join(f" {r[i]:<{widths[i]}} " for i in range(len(headers))) + "|"
    print(sep)
    print(fmt_row(headers))
    print(sep)
    for row in rows:
        print(fmt_row(row))
    print(sep)
    print()
