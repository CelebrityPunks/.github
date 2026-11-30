#!/usr/bin/env python3
"""AINTIA episode: a breakdown of Dan Koe's "How to fix your entire life in 1 day".

Commentary in our own words, with short credited quotes, and a pointer to the
original letter (letters.thedankoe.com). Reuses the channel renderer.

Usage:  python3 episodes/fix_your_life.py [out.mp4]
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import make_video as m  # noqa: E402
import visuals as v  # noqa: E402
from make_video import L, FONT_BOLD, FONT_BLACK, FONT_LIGHT, EMBER, GREY, WHITE  # noqa: E402

W, H = m.W, m.H
SAGE = (116, 127, 103)
SAGE_LT = (150, 162, 134)
DIM = (58, 58, 58)
INK = (13, 13, 13)

_fc = {}


def font(path, size):
    if (path, size) not in _fc:
        _fc[(path, size)] = ImageFont.truetype(path, size)
    return _fc[(path, size)]


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def mix(c, a, bg=INK):
    a = max(0.0, min(1.0, a))
    return tuple(int(c[i] * a + bg[i] * (1 - a)) for i in range(3))


def text_c(d, xy, text, f, fill, anchor="mm"):
    d.text(xy, text, font=f, fill=fill, anchor=anchor)


def caption(d, t, text, sub=None):
    a = ease(t / 0.8)
    text_c(d, (W / 2, 110), text, font(FONT_BLACK, 56), mix(WHITE, a))
    if sub:
        text_c(d, (W / 2, 172), sub, font(FONT_LIGHT, 34), mix(GREY, a))


# ------------------------------------------------------------------ diagrams
def calendar(img, t, dur):
    d = ImageDraw.Draw(img)
    cell, gap = 64, 12
    for g, (name, cx, filled_upto) in enumerate((("JANUARY", W * 0.3, 27), ("FEBRUARY", W * 0.7, 3))):
        start = 0.5 + g * 7.0
        if t < start:
            continue
        lt = t - start
        a = ease(lt / 0.8)
        text_c(d, (cx, 230), name, font(FONT_BLACK, 48), mix(WHITE, a))
        x0 = cx - (7 * cell + 6 * gap) / 2
        for i in range(31 if g == 0 else 28):
            r, c = divmod(i, 7)
            x, y = x0 + c * (cell + gap), 300 + r * (cell + gap)
            on_t = 0.6 + i * (0.16 if g == 0 else 0.5)
            done = i < filled_upto and lt > on_t
            k = ease((lt - on_t) / 0.3) if done else 0
            d.rounded_rectangle([x, y, x + cell, y + cell], 10,
                                fill=mix(SAGE, a * (0.25 + 0.75 * k)) if done else mix(DIM, a * 0.6))
            if done and k > 0.5:
                d.line([x + 18, y + 34, x + 28, y + 44, x + 47, y + 22], fill=mix(WHITE, k), width=6)
        if g == 0 and lt > 6.0:
            text_c(d, (cx, 760), "The gym is packed.", font(FONT_LIGHT, 40), mix(WHITE, ease((lt - 6) / 0.8)))
        if g == 1 and lt > 3.2:
            text_c(d, (cx, 760), "Back to normal.", font(FONT_BOLD, 40), mix(SAGE_LT, ease((lt - 3.2) / 0.8)))


IDENTITY_STEPS = ["You want a goal", "It becomes your lens", "You notice what serves it",
                  "You act, get feedback", "You repeat it", "“I am the type who...”",
                  "You defend it", "It sets your next goals"]


def identity_loop(img, t, dur):
    d = ImageDraw.Draw(img)
    caption(d, t, "The anatomy of identity", "How you became who you are, and who you'll become")
    cx, cy, R = W / 2, H / 2 + 70, 300
    n = len(IDENTITY_STEPS)
    per = (dur - 8) / n
    lit = (t - 1.2) / per
    # ring
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=mix(DIM, 0.9), width=4)
    prog = max(0, min(n, lit)) / n
    if prog > 0:
        d.arc([cx - R, cy - R, cx + R, cy + R], -90, -90 + 360 * prog, fill=SAGE, width=8)
    for i, label in enumerate(IDENTITY_STEPS):
        ang = -math.pi / 2 + 2 * math.pi * i / n
        x, y = cx + R * math.cos(ang), cy + R * math.sin(ang)
        k = ease(lit - i)
        d.ellipse([x - 20, y - 20, x + 20, y + 20], fill=mix(SAGE_LT if k > 0 else DIM, 0.3 + 0.7 * k) if k > 0 else DIM)
        text_c(d, (x, y), str(i + 1), font(FONT_BLACK, 22), INK if k > 0.5 else mix(WHITE, 0.5))
        lx = cx + (R + 46) * math.cos(ang)
        ly = cy + (R + 46) * math.sin(ang)
        anc = "lm" if math.cos(ang) > 0.2 else ("rm" if math.cos(ang) < -0.2 else "mm")
        if anc == "mm":
            ly += 18 * (1 if math.sin(ang) > 0 else -1)
        text_c(d, (lx, ly), label, font(FONT_BOLD, 32), mix(WHITE, 0.25 + 0.75 * k), anchor=anc)
    # the break point between 6 and 7
    if t > dur - 6.5:
        k = ease((t - (dur - 6.5)) / 0.8)
        ang = -math.pi / 2 + 2 * math.pi * 5.5 / n
        x, y = cx + R * math.cos(ang), cy + R * math.sin(ang)
        d.line([x - 34, y - 34, x + 34, y + 34], fill=mix(WHITE, k), width=8)
        d.line([x - 34, y + 34, x + 34, y - 34], fill=mix(WHITE, k), width=8)
        text_c(d, (cx, cy), "Break it here.", font(FONT_BLACK, 52), mix(SAGE_LT, k))


STAGES = [("Impulsive", "feeling = action"), ("Self-protective", "the world is dangerous"),
          ("Conformist", "the group's rules are reality"), ("Self-aware", "your inner life doesn't match"),
          ("Conscientious", "your own principles"), ("Individualist", "principles held loosely"),
          ("Strategist", "working the system, aware of yourself"),
          ("Construct-aware", "every framework is a useful fiction"), ("Unitive", "work, rest and play blur")]


def stages(img, t, dur):
    d = ImageDraw.Draw(img)
    caption(d, t, "9 stages of ego development", "Dan Koe's 80/20, drawn from ego-development research")
    x0, y_bottom, step_w, step_h = 260, 990, 150, 76
    per = (dur - 9) / len(STAGES)
    for i, (name, note) in enumerate(STAGES):
        k = ease((t - 1.0 - i * per) / 0.6)
        if k <= 0:
            continue
        x = x0 + i * step_w * 0.55
        y = y_bottom - (i + 1) * step_h
        band = t > dur - 7.5 and 3 <= i <= 7
        col = SAGE if band else (90, 90, 90)
        d.rounded_rectangle([x, y + 8, x + 70, y + step_h - 4], 8, fill=mix(col, k))
        text_c(d, (x + 35, y + step_h / 2 + 2), str(i + 1), font(FONT_BLACK, 30), mix(WHITE, k))
        text_c(d, (x + 92, y + step_h / 2 - 12), name, font(FONT_BOLD, 34), mix(WHITE, k), anchor="lm")
        text_c(d, (x + 92, y + step_h / 2 + 22), note, font(FONT_LIGHT, 27), mix(GREY, k), anchor="lm")
    if t > dur - 7.5:
        k = ease((t - (dur - 7.5)) / 0.8)
        text_c(d, (1560, 430), "Most readers:", font(FONT_LIGHT, 40), mix(WHITE, k))
        text_c(d, (1560, 500), "stages 4 to 8", font(FONT_BLACK, 56), mix(SAGE_LT, k))


def cyber(img, t, dur):
    d = ImageDraw.Draw(img)
    caption(d, t, "Cybernetics: the art of steering", "From the Greek kybernetikos, “good at steering”")
    tx, ty = 1620, 470
    pulse = 0.5 + 0.5 * math.sin(t * 3)
    for r, a in ((60, 0.15), (40, 0.3), (18, 1.0)):
        d.ellipse([tx - r, ty - r, tx + r, ty + r], outline=mix(SAGE_LT, a * (0.6 + 0.4 * pulse)), width=4)
    text_c(d, (tx, ty + 100), "GOAL", font(FONT_BLACK, 30), SAGE_LT)
    # a course that overshoots and corrects, narrowing toward the goal
    pts = []
    N = 400
    for i in range(N + 1):
        u = i / N
        x = 260 + (tx - 260) * u
        y = ty + 260 * math.exp(-3.2 * u) * math.cos(u * 14)
        pts.append((x, y))
    k = ease((t - 1.0) / (dur - 9))
    n = max(2, int(len(pts) * k))
    d.line(pts[:n], fill=mix(SAGE_LT, 0.9), width=5, joint="curve")
    hx, hy = pts[n - 1]
    px, py = pts[max(0, n - 6)]
    ang = math.atan2(hy - py, hx - px)
    ship = [(hx + 26 * math.cos(ang), hy + 26 * math.sin(ang)),
            (hx + 16 * math.cos(ang + 2.5), hy + 16 * math.sin(ang + 2.5)),
            (hx + 16 * math.cos(ang - 2.5), hy + 16 * math.sin(ang - 2.5))]
    d.polygon(ship, fill=WHITE)
    steps = ["HAVE A GOAL", "ACT", "SENSE", "COMPARE", "ADJUST"]
    cur = int(t * 1.2) % len(steps)
    xs = [W / 2 + (i - 2) * 300 for i in range(5)]
    for i, s in enumerate(steps):
        on = i == cur and t > 1.0
        text_c(d, (xs[i], 900), s, font(FONT_BLACK if on else FONT_BOLD, 34), SAGE_LT if on else mix(WHITE, 0.45))
        if i < 4:
            text_c(d, ((xs[i] + xs[i + 1]) / 2, 900), "→", font(FONT_LIGHT, 34), mix(WHITE, 0.35))


CLOCK_QS = [(11, 0, "What am I avoiding right now?"),
            (13, 30, "If someone filmed my last two hours, what would they say I want?"),
            (15, 15, "Am I moving toward the life I hate, or the one I want?"),
            (17, 0, "What important thing am I pretending isn't important?"),
            (19, 30, "What did I do today just to protect who I think I am?"),
            (21, 0, "When did I feel most alive today? Most dead?")]


def _wrap(text, f, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if f.getlength(trial) > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    lines.append(cur)
    return lines


def clock(img, t, dur):
    d = ImageDraw.Draw(img)
    caption(d, t, "During the day: interrupt the autopilot", "Set phone reminders with one question each")
    cx, cy, R = 540, 600, 260
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=mix(WHITE, 0.35), width=5)
    for h in range(12):
        a = math.pi * 2 * h / 12 - math.pi / 2
        r0 = R - (30 if h % 3 == 0 else 16)
        d.line([cx + r0 * math.cos(a), cy + r0 * math.sin(a), cx + (R - 6) * math.cos(a),
                cy + (R - 6) * math.sin(a)], fill=mix(WHITE, 0.6), width=5 if h % 3 == 0 else 3)
    per = (dur - 2) / len(CLOCK_QS)
    idx = min(len(CLOCK_QS) - 1, max(0, int((t - 1) / per)))
    lt = (t - 1) - idx * per
    # time sweeps smoothly from the previous slot to this one
    def minutes(i):
        hh, mm, _ = CLOCK_QS[i]
        return hh * 60 + mm
    prev = minutes(idx - 1) if idx > 0 else 9 * 60
    cur_m = prev + (minutes(idx) - prev) * ease(lt / 1.2)
    hh, mm = divmod(cur_m, 60)
    ah = math.pi * 2 * ((hh % 12) + mm / 60) / 12 - math.pi / 2
    am = math.pi * 2 * mm / 60 - math.pi / 2
    d.line([cx, cy, cx + R * 0.5 * math.cos(ah), cy + R * 0.5 * math.sin(ah)], fill=WHITE, width=12)
    d.line([cx, cy, cx + R * 0.8 * math.cos(am), cy + R * 0.8 * math.sin(am)], fill=SAGE_LT, width=6)
    d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=SAGE_LT)
    h_, m_, q = CLOCK_QS[idx]
    a = ease((lt - 0.8) / 0.8) * (1 - ease((lt - (per - 0.6)) / 0.6) if idx < len(CLOCK_QS) - 1 else 1)
    label = f"{(h_ - 1) % 12 + 1}:{m_:02d} {'am' if h_ < 12 else 'pm'}"
    text_c(d, (1000, 430), label, font(FONT_BLACK, 64), mix(SAGE_LT, a), anchor="lm")
    f = font(FONT_BOLD, 54)
    for j, line in enumerate(_wrap(q, f, 800)):
        text_c(d, (1000, 540 + j * 72), line, f, mix(WHITE, a), anchor="lm")


GAME = [("Rules", "your constraints"), ("Stakes", "your anti-vision"), ("Win condition", "your vision"),
        ("Mission", "your 1-year goal"), ("Boss fight", "your 1-month project"), ("Quests", "your daily levers")]


def game(img, t, dur):
    d = ImageDraw.Draw(img)
    caption(d, t, "Turn your life into a video game")
    cx, cy = 620, 610
    per = (dur - 8) / len(GAME)
    for i, (name, what) in enumerate(GAME):
        k = ease((t - 1.0 - i * per) / 0.7)
        if k <= 0:
            continue
        r = 360 - i * 58
        col = SAGE if i == len(GAME) - 1 else mix(SAGE_LT, 0.25 + 0.12 * i)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=mix(col, k), width=6 if i < 5 else 0,
                  fill=mix(SAGE, k) if i == len(GAME) - 1 else None)
        y = 330 + i * 92
        text_c(d, (1120, y), name, font(FONT_BLACK, 46), mix(WHITE, k), anchor="lm")
        text_c(d, (1120, y + 40), what, font(FONT_LIGHT, 30), mix(SAGE_LT, k), anchor="lm")
    if t > dur - 6:
        k = ease((t - (dur - 6)) / 0.8)
        text_c(d, (cx, cy), "YOU", font(FONT_BLACK, 40), mix(WHITE, k))


def blank(img, t, dur):
    pass


def embers_only(img, t, dur):
    v.embers(img, t, dur)


v.BACKGROUNDS.update({"calendar": calendar, "identity_loop": identity_loop, "stages": stages,
                      "cyber": cyber, "clock": clock, "game": game, "blank": blank,
                      "embers": embers_only})
m.NO_BAND |= {"calendar", "identity_loop", "stages", "cyber", "clock", "game"}

# ------------------------------------------------------------------ the script
SP = [L(" ", 0, 10)]                       # diagram scenes draw their own text
Q = lambda s: f"“{s}”"           # noqa: E731


def title(num, sub):  # 5-second section card
    return [L(num, 0.3, 170, FONT_BLACK, color=EMBER, style="slam"), L(sub, 1.2, 60, FONT_LIGHT)]


PLAN = [
    # COLD OPEN
    (9, "feed", 0.55, [L("New Year's resolutions are stupid.", 0.4, 80, FONT_BOLD, style="type"),
                       L("At least, the way most people make them.", 4.6, 54, FONT_LIGHT)]),
    (14, "calendar", 1.0, SP),
    (10, "ink", 0.75, [L("Not because you're lazy.", 0.4, 76, FONT_BOLD),
                       L("Because you're trying to change", 3.2, 64, FONT_LIGHT),
                       L("the wrong thing.", 4.8, 84, FONT_BLACK, color=EMBER, style="slam")]),
    (11, "embers", 0.9, [L("A breakdown of", 0.4, 48, FONT_LIGHT, color=GREY),
                         L(Q("How to fix your entire life in 1 day"), 1.2, 66, FONT_BLACK, color=EMBER),
                         L("by Dan Koe", 2.6, 48, FONT_LIGHT)]),
    (7, "blank", 1.0, [L("7 ideas. 1 protocol. 1 day.", 0.4, 84, FONT_BLACK, style="slam")]),

    # I
    (5, "blank", 1.0, title("I", "You're not the person who would be there.")),
    (11, "clones", 0.6, [L("Two ways to chase a goal:", 0.4, 64, FONT_LIGHT),
                         L("Change what you do.", 2.6, 84, FONT_BOLD),
                         L("Change who you are.", 5.2, 84, FONT_BLACK, color=EMBER, style="slam")]),
    (12, "pulse", 1.0, [L("The bodybuilder doesn't grind", 0.4, 72, FONT_BOLD),
                        L("to eat clean.", 1.8, 72, FONT_BOLD),
                        L("He'd have to grind to eat junk.", 5.0, 72, FONT_BLACK, color=EMBER)]),
    (12, "fp_draw", 0.7, [L("\u201cIf you want a specific outcome in life,", 0.4, 56, FONT_BOLD),
                          L("you must have the lifestyle that creates", 0.4, 56, FONT_BOLD),
                          L(f"that outcome long before you reach it.”", 0.4, 56, FONT_BOLD),
                          L("Dan Koe", 3.5, 40, FONT_LIGHT, color=GREY)]),
    (9, "blank", 1.0, [L("Change the person,", 0.4, 84, FONT_BOLD),
                       L("and the habits follow.", 2.4, 84, FONT_BLACK, color=EMBER, style="slam")]),

    # II
    (5, "blank", 1.0, title("II", "You don't actually want it. Yet.")),
    (9, "embers", 0.9, [L(Q("Trust only movement."), 0.4, 96, FONT_BLACK, style="slam"),
                        L("Alfred Adler", 2.5, 40, FONT_LIGHT, color=GREY)]),
    (11, "blank", 1.0, [L("All behavior is goal-oriented.", 0.4, 80, FONT_BOLD),
                        L("Even the behavior that hurts you.", 3.6, 72, FONT_BLACK, color=EMBER)]),
    (12, "feed", 0.5, [L("Procrastinating?", 0.4, 84, FONT_BLACK, style="slam"),
                       L("Maybe you're not undisciplined.", 2.6, 64, FONT_LIGHT),
                       L("Maybe you're avoiding judgment.", 5.6, 70, FONT_BOLD, color=EMBER)]),
    (12, "clones", 0.55, [L("Stuck in the dead-end job?", 0.4, 80, FONT_BLACK, style="slam"),
                          L("Maybe you're not a coward.", 2.6, 64, FONT_LIGHT),
                          L("Maybe you're choosing safety.", 5.6, 70, FONT_BOLD, color=EMBER)]),
    (10, "blank", 1.0, [L("To change your life,", 0.4, 80, FONT_BOLD),
                        L("change your goals.", 1.8, 92, FONT_BLACK, color=EMBER, style="slam"),
                        L("A goal isn't a finish line. It's a lens.", 4.5, 46, FONT_LIGHT)]),

    # III
    (5, "blank", 1.0, title("III", "You're afraid to be there.")),
    (30, "identity_loop", 1.0, SP),
    (12, "pulse", 1.0, [L("Threaten someone's body:", 0.4, 64, FONT_LIGHT),
                        L("fight or flight.", 1.8, 80, FONT_BOLD),
                        L("Threaten their identity:", 4.6, 64, FONT_LIGHT),
                        L("the exact same thing.", 6.0, 80, FONT_BLACK, color=EMBER)]),
    (10, "ink", 0.75, [L("Change means breaking the loop", 0.4, 68, FONT_BOLD),
                       L("between “this is who I am”", 2.6, 68, FONT_BOLD),
                       L("and defending it.", 4.6, 80, FONT_BLACK, color=EMBER, style="slam")]),

    # IV
    (5, "blank", 1.0, title("IV", "Your life lives at a level of mind.")),
    (27, "stages", 1.0, SP),
    (10, "blank", 1.0, [L("Whatever stage you're in,", 0.4, 72, FONT_BOLD),
                        L("moving up follows the same pattern.", 2.8, 64, FONT_BLACK, color=EMBER)]),

    # V
    (5, "blank", 1.0, title("V", "Intelligence is getting what you want.")),
    (11, "embers", 0.9, [L("\u201cThe only real test of intelligence", 0.4, 60, FONT_BOLD),
                         L("is if you get what you want out of life.”", 0.4, 60, FONT_BOLD),
                         L("Naval Ravikant", 3.0, 40, FONT_LIGHT, color=GREY)]),
    (9, "blank", 1.0, [L("Agency.", 0.4, 100, FONT_BLACK, style="slam"),
                       L("Opportunity.", 2.0, 100, FONT_BLACK, style="slam"),
                       L("Intelligence.", 3.6, 100, FONT_BLACK, color=EMBER, style="slam")]),
    (22, "cyber", 1.0, SP),
    (11, "blank", 1.0, [L("Low intelligence: hit a wall, quit.", 0.4, 68, FONT_LIGHT),
                        L("High intelligence: hit a wall, adjust.", 3.4, 68, FONT_BLACK, color=EMBER)]),

    # VI
    (5, "blank", 1.0, title("VI", "The 1-day protocol.")),
    (12, "pulse", 1.0, [L("Dissonance.", 0.4, 104, FONT_BLACK, style="slam"),
                        L("Uncertainty.", 2.2, 104, FONT_BLACK, style="slam"),
                        L("Discovery.", 4.0, 104, FONT_BLACK, color=EMBER, style="slam"),
                        L("The three phases of every identity flip.", 6.5, 44, FONT_LIGHT)]),
    (9, "fp_draw", 0.6, [L("MORNING", 0.4, 120, FONT_BLACK, style="slam"),
                         L("Dig up what you've learned to tolerate.", 2.0, 56, FONT_LIGHT)]),
    (13, "ink", 0.75, [L("What do you complain about", 0.4, 70, FONT_BOLD),
                       L("but never actually change?", 1.6, 70, FONT_BOLD),
                       L("What does your behavior say", 5.0, 70, FONT_BOLD),
                       L("you really want?", 6.2, 84, FONT_BLACK, color=EMBER)]),
    (13, "feed", 0.5, [L("If nothing changes for 5 years,", 0.4, 70, FONT_BOLD),
                       L("describe an average Tuesday.", 1.8, 70, FONT_BOLD),
                       L("Then do it for 10.", 5.5, 92, FONT_BLACK, color=EMBER, style="slam")]),
    (11, "clones", 0.55, [L("That's your anti-vision.", 0.4, 88, FONT_BLACK, color=EMBER, style="slam"),
                          L("The life you refuse to live.", 2.8, 64, FONT_LIGHT)]),
    (12, "fp_hold", 0.55, [L("Then your vision.", 0.4, 88, FONT_BLACK, color=EMBER, style="slam"),
                           L("Same Tuesday, three years out,", 2.8, 64, FONT_LIGHT),
                           L("living what you actually want.", 4.2, 64, FONT_LIGHT)]),
    (8, "blank", 1.0, [L("“I am the type of person who...”", 0.4, 76, FONT_BOLD, style="type")]),
    (10, "embers", 0.9, [L("\u201cDo not attempt to outsource", 0.4, 76, FONT_BOLD),
                         L("this contemplation to AI.”", 0.4, 76, FONT_BLACK, color=EMBER),
                         L("Dan Koe", 3.0, 40, FONT_LIGHT, color=GREY)]),
    (34, "clock", 1.0, SP),
    (9, "blank", 1.0, [L("EVENING", 0.4, 120, FONT_BLACK, style="slam"),
                       L("Turn the day into a direction.", 2.0, 56, FONT_LIGHT)]),
    (12, "ink", 0.75, [L("Name the real enemy.", 0.4, 84, FONT_BLACK, style="slam"),
                       L("Not people. Not circumstances.", 2.6, 64, FONT_LIGHT),
                       L("The pattern running you.", 5.0, 76, FONT_BOLD, color=EMBER)]),
    (11, "blank", 1.0, [L("One sentence for what you refuse to become.", 0.4, 54, FONT_BOLD),
                        L("One sentence for what you're building.", 3.4, 54, FONT_BOLD, color=EMBER)]),
    (14, "pulse", 1.0, [L("1 year: what proves the pattern broke?", 0.4, 54, FONT_BOLD),
                        L("1 month: what keeps that possible?", 3.2, 54, FONT_BOLD),
                        L("Tomorrow: 2 or 3 things your", 6.0, 54, FONT_BOLD, color=EMBER),
                        L("future self would simply do.", 6.0, 54, FONT_BOLD, color=EMBER)]),

    # VII
    (5, "blank", 1.0, title("VII", "Make it a game.")),
    (28, "game", 1.0, SP),
    (11, "embers", 0.9, [L("Play it long enough", 0.4, 76, FONT_BOLD),
                         L("and it stops being a game.", 2.0, 76, FONT_BOLD),
                         L("It becomes who you are.", 5.0, 84, FONT_BLACK, color=EMBER, style="slam")]),

    # CLOSE
    (12, "blank", 1.0, [L("Read the full letter", 0.4, 48, FONT_LIGHT, color=GREY),
                        L(Q("How to fix your entire life in 1 day"), 1.0, 62, FONT_BLACK),
                        L("by Dan Koe  ·  letters.thedankoe.com", 2.0, 44, FONT_BOLD, color=EMBER)]),
    (14, "logo", 1.0, SP),
]


def build(durations=None):
    scenes, bgs, t = [], [], 1.0
    for i, (dur, bg, dim, lines) in enumerate(PLAN):
        if durations:
            dur = durations[i]
        scenes.append((t, t + dur, lines))
        bgs.append((bg, dim))
        t += dur + 0.6
    return scenes, bgs, t + 1.0


m.SCENES, m.SCENE_BG, m.DURATION = build()


def pad_expr():
    # Slowly evolving pad: four drones (A, F, C, G) cross-fading on a 2-minute cycle.
    roots = [55.0, 43.65, 65.41, 49.0]
    parts = []
    for k, f0 in enumerate(roots):
        env = f"(0.5-0.5*cos(2*PI*mod(t-{30 * k},120)/120))"
        parts.append(f"{env}*(0.26*sin(2*PI*{f0}*t)+0.13*sin(2*PI*{f0 * 1.5}*t)+0.07*sin(2*PI*{f0 * 2}*t))")
    return "(" + "+".join(parts) + ")*(0.85+0.15*sin(2*PI*0.06*t))*0.75"


def audio_filter():
    D = m.DURATION
    return (f"aevalsrc='{pad_expr()}|{pad_expr()}':s=48000:d={D},afade=t=in:st=0:d=4,"
            f"afade=t=out:st={D - 6}:d=6,lowpass=f=1000,volume=0.9")


m.audio_filter = audio_filter

VO_LEAD, VO_TAIL = 0.5, 1.15   # seconds of air before / after each spoken line


def add_voiceover(voice="af_heart", speed=0.94):
    """Synthesise the VO, stretch scenes to fit it, and swap the audio for the mixed track."""
    import voiceover
    from fix_your_life_vo import VO
    assert len(VO) == len(PLAN), (len(VO), len(PLAN))
    work = os.path.join(os.path.dirname(HERE), "out", "vo_cache")
    os.makedirs(work, exist_ok=True)
    clips = voiceover.synth(VO, voice=voice, speed=speed, cache_dir=work)
    durs = [max(p[0], c[1] + VO_LEAD + VO_TAIL) if c[1] else p[0] for p, c in zip(PLAN, clips)]
    m.SCENES, m.SCENE_BG, m.DURATION = build(durs)
    starts = [sc[0] + VO_LEAD for sc in m.SCENES]
    wav = voiceover.mix(clips, starts, m.DURATION, pad_expr(), os.path.join(work, "mix.wav"), work)
    m.audio_filter = lambda: f"amovie={wav}"


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--vo" in sys.argv:
        voice = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--voice=")), "af_heart")
        speed = float(next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--speed=")), 0.94))
        add_voiceover(voice, speed)
    out = args[0] if args else os.path.join(os.path.dirname(HERE), "out", "fix_your_life.mp4")
    sys.argv = [sys.argv[0], out]
    print(f"duration: {m.DURATION / 60:.1f} min, {len(m.SCENES)} scenes")
    m.main()
