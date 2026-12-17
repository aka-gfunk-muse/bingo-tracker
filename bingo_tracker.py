#!/usr/bin/env python3
"""Multi-card bingo tracker (built for a 10-card school bingo game).
State: bingo_state.json next to this file.
Cards: [{"id": "12345", "name": "Employee", "grid": [[...5 rows of 5...]]}]
Grid values are ints, or "FREE"/0/null for the center. Columns are B I N G O.
Patterns: line (rows/cols/diags), four_corners, blackout, x, plus.
Usage:
  bingo_tracker.py validate          # check every card, print readback
  bingo_tracker.py call B12 [I22..]  # mark called numbers, report bingo/one-away
  bingo_tracker.py undo              # remove last called number
  bingo_tracker.py status            # called numbers + closest cards
  bingo_tracker.py boards            # ASCII boards, 3 across, * marks called numbers
  bingo_tracker.py pattern blackout  # switch win pattern mid-game
  bingo_tracker.py reset-calls       # clear called numbers (new game)
  bingo_tracker.py assign-random "Name One" "Name Two" ...  # one-time fair shuffle of names onto loaded card IDs; refuses to re-roll once locked
"""
import json, secrets, sys
from datetime import datetime, timezone
from pathlib import Path

STATE = Path(__file__).with_name("bingo_state.json")
RANGES = [(1,15),(16,30),(31,45),(46,60),(61,75)]
LETTERS = "BINGO"

def load():
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"pattern": "line", "cards": [], "called": []}

def save(s):
    STATE.write_text(json.dumps(s, indent=2))

def cell(v):
    return None if v in (None, 0, "FREE", "free", "Free", "") else int(v)

def validate_card(card):
    errs, grid = [], card.get("grid", [])
    if len(grid) != 5 or any(len(r) != 5 for r in grid):
        return [f"card {card.get('id')}: grid is not 5x5"]
    seen = set()
    for r in range(5):
        for c in range(5):
            v = cell(grid[r][c])
            if r == 2 and c == 2:
                continue  # free center, whatever is printed there
            if v is None:
                errs.append(f"{card.get('id')} {LETTERS[c]}{r+1}: blank outside center")
                continue
            lo, hi = RANGES[c]
            if not lo <= v <= hi:
                errs.append(f"{card.get('id')} {LETTERS[c]} column: {v} outside {lo}-{hi} (likely misread)")
            if v in seen:
                errs.append(f"{card.get('id')}: duplicate {v}")
            seen.add(v)
    return errs

def lines_for(pattern):
    if pattern == "line":
        L = [[(r,c) for c in range(5)] for r in range(5)]
        L += [[(r,c) for r in range(5)] for c in range(5)]
        L += [[(i,i) for i in range(5)], [(i,4-i) for i in range(5)]]
        return L
    if pattern == "four_corners":
        return [[(0,0),(0,4),(4,0),(4,4)]]
    if pattern == "blackout":
        return [[(r,c) for r in range(5) for c in range(5)]]
    if pattern == "x":
        return [[(i,i) for i in range(5)] + [(i,4-i) for i in range(4)]]
    if pattern == "plus":
        return [[(2,c) for c in range(5)] + [(r,2) for r in range(5) if r != 2]]
    raise ValueError(f"unknown pattern {pattern}")

def marked(card, called):
    return [[(r==2 and c==2) or cell(card["grid"][r][c]) in called
             for c in range(5)] for r in range(5)]

def assess(state):
    called = set(state["called"])
    out = []
    for card in state["cards"]:
        m = marked(card, called)
        best = None
        best_sets = []
        for line in lines_for(state["pattern"]):
            missing = [cell(card["grid"][r][c]) for r,c in line if not m[r][c]]
            if best is None or len(missing) < len(best):
                best = missing
                best_sets = [missing]
            elif len(missing) == len(best) and missing not in best_sets:
                best_sets.append(missing)
        # Every distinct number that completes a line at the best distance,
        # so a card one away on two lines reports both outs, not just one.
        outs = sorted({n for s in best_sets for n in s}) if best else []
        out.append({"id": card["id"], "name": card.get("name","?"),
                    "needed": best, "outs": outs, "bingo": len(best) == 0})
    return out

def parse_call(tok):
    tok = tok.strip().upper().lstrip("BINGO-")
    n = int(tok)
    if not 1 <= n <= 75:
        raise ValueError(f"{n} is not a bingo number")
    return n

def label(n):
    return f"{LETTERS[(n-1)//15]}-{n}"

def report(state, just_called=None):
    rows = assess(state)
    wins = [r for r in rows if r["bingo"]]
    one = [r for r in rows if len(r["needed"]) == 1]
    if just_called:
        hit = [r["name"] for r in rows
               if any(cell(c["grid"][rr][cc]) == just_called
                      for c in state["cards"] if c["id"] == r["id"]
                      for rr in range(5) for cc in range(5))]
        print(f"{label(just_called)} marked on: {', '.join(hit) if hit else 'no cards'}")
    for w in wins:
        print(f"BINGO: {w['name']} (card {w['id']})")
    for o in one:
        if not o["bingo"]:
            print(f"One away: {o['name']} (card {o['id']}) needs "
                  + " or ".join(label(n) for n in o["outs"]))
    if not wins and not one:
        rows.sort(key=lambda r: len(r["needed"]))
        if rows:
            print("Closest:", "; ".join(
                f"{r['name']} needs {len(r['needed'])}" for r in rows[:3]))
    print(f"Called ({len(state['called'])}): "
          + ", ".join(label(n) for n in state["called"]))

def short_name(name):
    return name.split()[0] if name else "?"

def print_boards(state):
    called = set(state["called"])
    cards = sorted(state["cards"], key=lambda c: str(c["id"]))
    for start in range(0, len(cards), 3):
        group = cards[start:start + 3]
        print("   ".join(f"{c['id']} {short_name(c.get('name','?')):<15}" for c in group).rstrip())
        for r in range(5):
            rows = []
            for c in group:
                cells = []
                for col in range(5):
                    v = cell(c["grid"][r][col])
                    if r == 2 and col == 2:
                        cells.append(" FR")
                    else:
                        cells.append(f"{'*' if v in called else ' '}{v:>2}")
                rows.append(" ".join(cells))
            print("   ".join(rows))
        if start + 3 < len(cards):
            print()

def main(argv):
    s = load()
    cmd = argv[1] if len(argv) > 1 else "status"
    if cmd == "validate":
        errs = [e for card in s["cards"] for e in validate_card(card)]
        for card in s["cards"]:
            print(f"Card {card['id']} - {card.get('name','?')}")
            for row in card["grid"]:
                print("  " + " ".join(f"{str(v):>4}" for v in row))
        print("ERRORS:\n" + "\n".join(errs) if errs
              else f"All {len(s['cards'])} cards valid.")
        return 1 if errs else 0
    if cmd == "call":
        for tok in argv[2:]:
            n = parse_call(tok)
            if n in s["called"]:
                print(f"{label(n)} already called, skipping")
                continue
            s["called"].append(n)
            save(s)
            report(s, just_called=n)
        return 0
    if cmd == "undo":
        if s["called"]:
            print("Removed", label(s["called"].pop()))
            save(s)
        report(s)
        return 0
    if cmd == "pattern":
        lines_for(argv[2])  # validate
        s["pattern"] = argv[2]
        save(s)
        print("Pattern:", argv[2])
        report(s)
        return 0
    if cmd == "reset-calls":
        s["called"] = []
        save(s)
        print("Called numbers cleared for a new game.")
        return 0
    if cmd == "assign-random":
        if s.get("assignment_locked"):
            print("Assignment is already locked; refusing to re-roll.")
            for card in sorted(s["cards"], key=lambda c: str(c["id"])):
                print(f"{card.get('name','?')} -> card {card['id']}")
            return 1
        names = [n.strip() for n in argv[2:] if n.strip()]
        if len(names) != len(s["cards"]) or not names:
            print(f"Need exactly {len(s['cards'])} names for {len(s['cards'])} loaded cards; got {len(names)}.")
            return 2
        if len(set(n.casefold() for n in names)) != len(names):
            print("Duplicate names in the list; fix that before assigning.")
            return 2
        # Sort both sides first so the order names are listed in,
        # and the order cards were loaded in, cannot influence the result.
        cards = sorted(s["cards"], key=lambda c: str(c["id"]))
        shuffled = sorted(names, key=str.casefold)
        secrets.SystemRandom().shuffle(shuffled)
        for card, name in zip(cards, shuffled):
            card["name"] = name
        s["cards"] = cards
        s["assignment_locked"] = True
        s["assignment_method"] = "names sorted, then shuffled with secrets.SystemRandom onto card IDs sorted ascending; input order has no effect"
        s["assigned_at"] = datetime.now(timezone.utc).isoformat()
        save(s)
        print("Locked random assignment (no re-rolls):")
        for card in cards:
            print(f"{card['name']} -> card {card['id']}")
        return 0
    if cmd == "boards":
        print_boards(s)
        return 0
    if cmd == "status":
        print(f"Pattern: {s['pattern']} | Cards loaded: {len(s['cards'])}")
        report(s)
        return 0
    print(__doc__)
    return 2

if __name__ == "__main__":
    sys.exit(main(sys.argv))
