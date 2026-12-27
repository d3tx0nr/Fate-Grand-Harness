# everything the engine reads, against values typed by looking at the frames (tests/frames.json, tests/frames/)
# run it directly for the table: uv run python tests/test_reading.py
import collections
import json
import logging
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from frame_game import FrameGame
from fgo_mcp.battle import party
from fgo_mcp.battle.actions import Battle
from fgo_mcp.fga.locations import Locations
from fgo_mcp.fga.screen import classify
from fgo_mcp.fga.vision import Snapshot
from fgo_mcp.readers import hud, party_screen, quests, support_list, terminal
from fgo_mcp.screens.registry import FGA_TO_TYPE

logging.disable(logging.WARNING)   # the ocr logs every start
LABELS = json.loads((ROOT / "tests" / "frames.json").read_text())
FRAMES = ROOT / "tests" / "frames"
ALLOWED_DROP = 1   # per feature, a borderline value can be read differently on another machine

def plain(text) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in text.lower() if c.isascii() and c.isalnum())

def check_screen(game, want: str):
    got = FGA_TO_TYPE.get(classify(Snapshot(game.game_image()), Locations(game.ensure_area())), "unknown")
    # a single frame doesn't show that a battle is running, the engine turns these two into battle_busy itself
    if want == "battle_busy" and got in ("unknown", "story"):
        got = "battle_busy"
    yield "screen", want, got

def check_command(game, want: dict):
    """(what, right value, read value) for everything on the command screen"""
    h = hud.read(game)
    for what in ("turn", "wave", "enemies_left", "target"):
        yield what, want[what], getattr(h, what)
    for slot in range(3):
        yield f"our hp S{slot + 1}", want["hp"][slot], h.hp[slot]
        yield f"our np S{slot + 1}", want["np"][slot], h.np[slot]

    enemies = {str(e.slot): e for e in h.enemies if e.hp or e.name}
    for slot in sorted(set(want["enemies"]) | set(enemies)):
        e = enemies.get(slot)
        who, cls, hp = want["enemies"].get(slot, (None, None, None))
        yield f"enemy hp E{slot}", hp, e and e.hp
        yield f"enemy name E{slot}", plain(who), plain(e and e.name)
        yield f"enemy class E{slot}", cls, e and e.cls

    skills = [(s + 1, k + 1) for s in range(3) for k in range(len(want["cooldowns"][s]))]
    cooling = hud.read_skill_cooldowns(game, skills)
    for s, k in skills:
        yield f"cooldown S{s} skill {k}", want["cooldowns"][s - 1][k - 1], cooling.get((s, k), 0)

    for (who, cls, level), fs in zip(want["party"], party.scan(game)):
        yield f"our name S{fs.slot}", True, plain(who) in plain(f"{fs.name} {fs.raw}")
        yield f"our class S{fs.slot}", cls, fs.cls
        yield f"our level S{fs.slot}", level, fs.level

def check_cards(game, want: str):
    b = Battle(game)
    for card, right in zip(b.read_cards(s=b.snap(), frames=1), want):
        yield f"card type c{card.card}", right, card.type

def check_menu(game, want: dict):
    ap = terminal.read_ap(game)
    yield "ap", want["ap"], ap and list(ap)
    if "title" in want:
        yield "place title", True, plain(want["title"]) in plain(terminal.read_title(game, wait_s=0))
    if "quests" in want:
        rows = [(plain(r.title), r.ap) for r in quests.read_quests(game)]
        for n, (title, ap) in enumerate(want["quests"], 1):
            yield f"quest row R{n}", True, (plain(title), ap) in rows
    if "entries" in want:
        entries = plain(" ".join(e.text for e in terminal.read_entries(game)))
        for n, entry in enumerate(want["entries"], 1):
            yield f"terminal entry R{n}", True, plain(entry) in entries
    if "places" in want:
        places = [e.text for e in terminal.read_map_places(game)]
        for n, place in enumerate(want["places"], 1):
            yield f"map place R{n}", True, any(plain(p.replace("[NEXT]", "")) == plain(place) for p in places)
        yield "map next", want.get("next", False), any("NEXT" in p for p in places)

def check_support(game, want: dict):
    L = Locations(game.ensure_area())
    yield "support tab", want["tab"], support_list.selected_tab(game, L)
    rows = support_list.read(game, Snapshot(game.game_image()), L)
    for n, (who, np_level, skills) in enumerate(want["rows"], 1):
        r = rows[n - 1] if n <= len(rows) else None
        yield f"support name R{n}", plain(who), plain(r and r.name)
        yield f"support np level R{n}", np_level, r and r.np_level
        yield f"support skills R{n}", skills, r and list(r.skills)

def check_party(game, want: list):
    members = {m.pos: m for m in party_screen.read_party(game)[1]}
    for pos, (cls, level) in enumerate(want, 1):
        m = members.get(pos)
        yield f"party class R{pos}", cls, m and m.cls
        yield f"party level R{pos}", level, m and m.level

CHECKS = {"screen": check_screen, "battle": check_command, "cards": check_cards, "menu": check_menu,
          "support": check_support, "party": check_party}

def results():
    for name, wants in LABELS["frames"].items():
        game = FrameGame(str(FRAMES / f"{name}.jpg"))
        for kind, want in wants.items():
            for what, right, got in CHECKS[kind](game, want):
                yield name, what, right, got

def feature(what: str) -> str:
    """"our hp S1" and "our hp S2" are both "our hp" """
    return " ".join(w for w in what.split() if not (w[0] in "SEcR" and w[1:].isdigit()) and not w.isdigit())

def test_reading():
    good = collections.Counter()
    for name, what, right, got in results():
        good[feature(what)] += right == got
    # the right values per feature as of the last STATS.md
    worse = {f: f"{good[f]}, was {n}" for f, n in LABELS["right"].items() if good[f] < n - ALLOWED_DROP}
    assert not worse

if __name__ == "__main__":
    total = collections.Counter()
    good = collections.Counter()
    for name, what, right, got in results():
        key = feature(what), name.split("_")[0]
        total[key] += 1
        good[key] += right == got
        if right != got:
            print(f"wrong: {name} {what}: is {right!r}, read {got!r}")
    for f in dict.fromkeys(f for f, _ in total):
        print(f"{f:16}", *(f"{d} {good[f, d]}/{total[f, d]}  " for d in ("tablet", "phone")))
    print(f"right: {sum(good.values())} of {sum(total.values())}")
