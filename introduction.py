"""The Introduction page: its words and drawings. build.py puts them on the page.

Every "Class 5" or "Classes 1 to 3" in here becomes a link by itself. The drawings are given
to(number), the page of a class, for the boxes that are links.

The same introduction is in pdfs/ as a PDF, so a change here needs a new PDF too.
"""

import html
import re

TITLE = "Yafeh Sha'ah Achas: An Introduction"
SUBTITLE = 'A maamar of the Mitteler Rebbe, taught in 21 classes by Rabbi YY Jacobson'
PDF = "Yafeh Shaah Achas - Introduction.pdf"

INK, GREY, STONE, CREAM = "#1f1f1f", "#5c5a55", "#8b8574", "#f3f0e8"
RUST, RUSTL = "#9a4a2e", "#f6e9e2"      # what was taken over
BLUE, BLUEL = "#2c5270", "#e6edf2"      # what is healing or whole
SUN, SUNL = "#d6a33c", "#faf1dc"        # the soul, and light
ARROWS = {STONE: "s", RUST: "r", BLUE: "b"}

# ---------- Drawing ----------

def T(x, y, lines, size=14, fill=INK, w=400, anchor="middle", italic=False, lh=1.22):
    """One or more lines of text; y is the baseline of the first line."""
    if isinstance(lines, str): lines = [lines]
    st = ' font-style="italic"' if italic else ""
    return "".join(f'<text x="{x}" y="{y + i*size*lh:.1f}" font-size="{size}" font-weight="{w}" fill="{fill}" text-anchor="{anchor}"{st}>{html.escape(l)}</text>'
                   for i, l in enumerate(lines))

def R(x, y, w, h, fill="#fff", stroke=STONE, sw=1, r=5, dash=""):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>'

def A(d, color=STONE, sw=1.6, dash=""):
    """A line with an arrowhead, given as an SVG path."""
    m = ARROWS[color]
    da = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}"{da} marker-end="url(#arrow-{m})"/>'

def wide(w, h, body, label):
    """One picture. On a phone it scrolls sideways. It can hold links, so it is a group and not an image."""
    return (f'<div class="figure wide"><div class="scroll"><svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="group" aria-label="{html.escape(label)}">'
            f'{body}</svg></div></div>')

def two(h, left, right, label):
    """Two pictures side by side, which stack on a phone."""
    one = lambda x, body: f'<svg viewBox="{x} 0 340 {h}" width="340" height="{h}" aria-hidden="true">{body}</svg>'
    return f'<div class="figure two" role="img" aria-label="{html.escape(label)}">{one(0, left)}{one(360, right)}</div>'

def arrowheads():
    """The arrowheads that all the drawings use. They are on the page once."""
    marks = "".join(f'<marker id="arrow-{k}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M0 0.8 L9 5 L0 9.2 z" fill="{c}"/></marker>'
                    for c, k in ARROWS.items())
    return f'<svg class="hidden" width="0" height="0" aria-hidden="true"><defs>{marks}</defs></svg>'

def box(to, x, y, w, h, cls, title, sub, color=STONE, fill="#fff", ts=15, ss=12.5):
    """A map box: class number on top, then a title, then a short line. The box is a link to its class.
    When it covers several pages it goes to the first one, and build.py links each number in the label."""
    cx = x + w/2
    label = T(cx, y + 17, cls, 11.5, color if color != STONE else GREY, 600)
    title = [title] if isinstance(title, str) else title
    words = T(cx, y + 35, title, ts, INK, 600, lh=1.12)
    words += T(cx, y + 52 + (len(title)-1)*ts*1.12, sub, ss, GREY, lh=1.16)
    pages = list(dict.fromkeys(to(int(n)) for n in re.findall(r"\d+", cls)))
    shape = R(x, y, w, h, fill, color, 1.2)
    if len(pages) == 1:
        return f'<a href="{pages[0]}">{shape}{label}{words}</a>'
    return f'<a class="range" href="{pages[0]}">{shape}{words}</a>{label}'

# diagram 1: where da'as sends the longing
def fig_fork(to):
    b = R(210, 2, 280, 46, SUNL, SUN, 1.4, 23) + T(350, 31, "Every soul wants to feel alive", 16.5, INK, 600)
    b += A("M350 48 V70")
    b += R(200, 73, 300, 50, "#fff", STONE, 1.3) + T(350, 94, "Da'as says: this is where you will feel it", 15, INK, 600) + T(350, 112, "Which way does it point?", 12.5, GREY, italic=True)
    b += A("M270 123 C250 146 170 138 168 162", RUST) + A("M430 123 C450 146 530 138 532 162", BLUE)
    b += R(8, 166, 320, 94, RUSTL, RUST, 1.2) + T(168, 187, "Toward a substitute", 15.5, RUST, 600)
    b += T(168, 207, ["Food, money, winning, praise, a phone.", "Now this one thing is my oxygen, and asking", "me to drop it is asking me not to breathe."], 13.5)
    b += R(372, 166, 320, 94, BLUEL, BLUE, 1.2) + T(532, 187, "Toward the source of life", 15.5, BLUE, 600)
    b += T(532, 207, ["The same food, the same money, the same people.", "I can enjoy each of them, and when one is taken", "away I am still whole."], 13.5)
    return wide(700, 264, b, "A flow chart. Every soul wants to feel alive. Da'as points this longing toward a substitute, which becomes oxygen, or toward the source of life, and then a person can enjoy things and stay whole.")

# diagram 2: the sun and the ray
def fig_sun(to):
    def sun(cx, cy, r):
        return f'<circle cx="{cx}" cy="{cy}" r="{r+9}" fill="{SUN}" opacity=".22"/><circle cx="{cx}" cy="{cy}" r="{r}" fill="{SUN}"/>'
    names = ["supper", "work", "a compliment", "a friend", "a day off"]
    ys = [48, 81, 114, 147, 180]
    left = R(0, 0, 340, 246, "#fff", BLUE, 1) + T(170, 22, "A ray in each thing", 15, BLUE, 600)
    for y in ys: left += f'<line x1="84" y1="114" x2="206" y2="{y}" stroke="{SUN}" stroke-width="3" stroke-linecap="round"/>'
    left += sun(70, 114, 30) + T(70, 119, "the soul", 13, INK, 600)
    for n, y in zip(names, ys): left += T(218, y+5, n, 14, INK, anchor="start")
    left += T(170, 214, ["Take one of them away, and that ray goes back", "into the sun. The sun is still there."], 13, GREY)
    right = R(360, 0, 340, 246, "#fff", RUST, 1) + T(530, 22, "The whole sun in one thing", 15, RUST, 600)
    right += f'<circle cx="430" cy="114" r="30" fill="none" stroke="{STONE}" stroke-width="1.3" stroke-dasharray="4 4"/>' + T(430, 118, "empty", 13, GREY)
    right += f'<path d="M464 114 H548" stroke="{RUST}" stroke-width="1.6" stroke-dasharray="4 4" fill="none" marker-end="url(#arrow-r)"/>'
    right += sun(606, 114, 34) + T(606, 111, ["a com-", "pliment"], 13, INK, 600, lh=1.1)
    for n, y in (("supper", 48), ("work", 66), ("a friend", 167), ("a day off", 185)): right += T(606, y+3, n, 13, "#8f8a80")
    right += T(530, 214, ["Take this away, and a person feels that", "his life was taken."], 13, GREY)
    return two(248, left, right, "Two pictures. In the first, the soul is a sun with a ray going to supper, work, a compliment, a friend and a day off. In the second, the whole sun sits inside a compliment, and everything else is dim.")

# diagram 3: the map of the maamar
def fig_map(to):
    b = R(0, 78, 668, 292, "#fbf9f4", "#ddd8ca", 1, 8) + R(0, 384, 668, 290, "#f4f7f9", "#cfdae2", 1, 8) + R(0, 688, 668, 116, CREAM, "#ddd8ca", 1, 8)
    # the question
    b += f'<a href="{to(1)}">' + R(110, 0, 480, 56, CREAM, STONE, 1.3) + T(350, 20, "THE QUESTION   (CLASS 1)", 11.5, GREY, 600) + T(350, 42, "How can one hour here be worth more than all of the World to Come?", 15.5, INK, 600) + "</a>"
    b += A("M350 56 V76")
    # band 1
    b += T(16, 99, "THE DIAGNOSIS", 12.5, RUST, 600, "start") + T(652, 99, "Class 20 reads this half again", 12, GREY, 400, "end", True)
    xs = [14, 177, 340, 503]
    data = [("CLASS 1", ["Seven nations,", "one Amalek"], ["seven broken middos and", "the mindset feeding them"]),
            ("CLASS 2", ["Two ways to", "feel alive"], ["why I can't let go, and", "why a tzaddik can"]),
            ("CLASS 3", ["Food, money,", "closeness"], ["the same act is a gift", "to one, oxygen to another"]),
            ("CLASS 4", ["Anger, praise,", "memory"], ["why disagreement can", "feel like murder"])]
    for x, (c, t, s) in zip(xs, data): b += box(to, x, 110, 151, 98, c, t, s, STONE, ss=12)
    for x in xs[:3]: b += A(f"M{x+151} 159 H{x+162}")
    b += A("M334 208 V226")
    b += box(to, 189, 229, 290, 56, "CLASSES 5 AND 6", "How much of me did it take?", "", STONE, ts=16)
    b += A("M250 285 C235 298 172 292 168 306", RUST) + A("M418 285 C433 298 498 292 500 306", RUST)
    b += R(22, 309, 292, 50, RUSTL, RUST, 1.2) + T(168, 330, "A part of me", 16, RUST, 600) + T(168, 348, "called the middos of Amalek", 12.5, GREY)
    b += R(354, 309, 292, 50, RUST, RUST, 1.2) + T(500, 330, "My whole sense of \"I\"", 16, "#fff", 600) + T(500, 348, "called the head of Amalek", 12.5, "#fff")
    b += A("M168 359 V407") + A("M500 359 V407")
    # band 2
    b += T(16, 402, "THE HEALING", 12.5, BLUE, 600, "start") + T(652, 402, "Class 21 reads this half again", 12, GREY, 400, "end", True)
    b += box(to, 22, 411, 292, 84, "CLASSES 7 TO 11", "The first Gehinnom", ["I see what I was chasing for what it is,", "and I let go of it. This can happen here."], BLUE)
    b += box(to, 354, 411, 292, 84, "CLASS 12", "The second Gehinnom", ["The false \"I\" itself comes to an end,", "and a person starts over."], BLUE)
    b += A("M168 495 V514", BLUE) + A("M500 495 V514", BLUE)
    b += f'<a href="{to(13)}">' + R(22, 517, 624, 48, "#fff", BLUE, 1.2) + T(334, 535, "CLASSES 13 AND 14", 11.5, BLUE, 600) + T(334, 555, "Nobody is getting even with you. The evil is the Gehinnom, and the mitzvah is the Gan Eden.", 14.5, INK, 600) + "</a>"
    b += A("M168 565 V581", BLUE) + A("M500 565 V581", BLUE)
    b += box(to, 22, 584, 292, 80, "CLASS 15", "The first Gan Eden", ["A light that I delight in,", "with levels that never end"], BLUE, SUNL)
    b += box(to, 354, 584, 292, 80, "CLASSES 15 TO 17", "The second Gan Eden", ["I want only Hashem Himself,", "and there I am home"], BLUE, SUNL)
    b += A("M500 664 V709", BLUE)
    # band 3
    b += T(16, 706, "THE ANSWER", 12.5, INK, 600, "start")
    b += box(to, 354, 712, 292, 82, "CLASS 18", "\"One hour\"", ["One turn to Hashem Himself is worth", "more than all the levels together"], INK)
    b += A("M354 753 H318")
    b += box(to, 22, 712, 292, 82, "CLASS 19", "\"And good deeds\"", ["Bring it home, into the Torah and", "mitzvos of an ordinary day"], INK)
    # back to the first line
    b += A("M646 753 H688 V28 H594", STONE, 1.5, "5 4")
    b += f'<text x="0" y="0" font-size="12.5" font-style="italic" fill="{GREY}" text-anchor="middle" transform="translate(682 400) rotate(-90)" stroke="#fff" stroke-width="0">back to the line it opened with</text>'
    return wide(700, 806, b, "A map of the whole maamar. The question leads to the diagnosis in Classes 1 to 6, which splits into two levels. Each level has its own Gehinnom and its own Gan Eden in Classes 7 to 17. The answer comes in Classes 18 and 19 and goes back to the opening question.")

# diagram 4: sunlight and the sun
def fig_light(to):
    left = R(0, 0, 340, 176, "#fff", "#ddd8ca", 1) + T(170, 21, "Light comes in levels", 15, INK, 600)
    left += f'<circle cx="38" cy="86" r="22" fill="{SUN}"/>'
    cols = [("1", 68, 60), (".55", 138, 60), (".25", 208, 60), (".1", 278, 50)]
    for o, x, w in cols: left += f'<rect x="{x}" y="54" width="{w+(8 if x<270 else 0)}" height="64" fill="{SUN}" opacity="{o}"/>'
    for x in (134, 204, 274): left += f'<rect x="{x}" y="44" width="6" height="84" fill="{STONE}"/>'
    for x, l in ((98, "open air"), (170, "window"), (240, "curtain"), (304, "inner room")): left += T(x, 142, l, 12, GREY)
    left += T(170, 164, "the first Gan Eden", 13.5, BLUE, 600)
    right = R(360, 0, 340, 176, "#fff", "#ddd8ca", 1) + T(530, 21, "The sun itself has no levels", 15, INK, 600)
    for x in (420, 493, 567, 640): right += f'<circle cx="{x}" cy="86" r="23" fill="{SUN}"/>'
    for x in (453.5, 527, 600.5): right += f'<rect x="{x}" y="44" width="6" height="84" fill="{STONE}"/>'
    right += T(530, 142, "behind any number of curtains it is still the sun", 12.5, GREY)
    right += T(530, 164, "the second Gan Eden, and \"one hour\"", 13.5, BLUE, 600)
    return two(178, left, right, "Two pictures. Sunlight gets weaker behind a window, a curtain and an inner room. The sun itself is the same behind any number of curtains.")

# diagram 5: running and returning
def fig_loop(to):
    b = R(8, 58, 196, 66, "#fff", STONE, 1.2) + T(106, 83, "An ordinary day", 15.5, INK, 600) + T(106, 104, "4:45 in the afternoon", 13, GREY, italic=True)
    b += R(496, 58, 196, 66, SUNL, SUN, 1.4) + T(594, 83, "Hashem Himself", 15.5, INK, 600) + T(594, 104, "nothing else will do", 13, GREY, italic=True)
    b += A("M150 56 C240 8 460 8 550 54", BLUE, 2) + T(350, 14, "Teshuvah: I run to Him", 14, BLUE, 600)
    b += A("M550 126 C460 174 240 174 150 128", BLUE, 2) + T(350, 182, "Torah and mitzvos: I bring it home", 14, BLUE, 600)
    b += T(350, 86, ["Light without a vessel can't last,", "and a vessel without light is empty."], 13.5, GREY, italic=True)
    return wide(700, 190, b, "A loop. Teshuvah runs from an ordinary day to Hashem Himself, and Torah and mitzvos bring it back home.")

# diagram 6: where each class falls in the printed text
def fig_pages(to):
    P0, L = 241, 30.0                       # first page, about 30 lines on a page
    X = lambda p: 6 + (p - P0) * 43.0       # 16 pages across
    ends = [("1", 242.45), ("2", 243.1), ("3", 244.47), ("4", 245.37), ("5-6", 247), ("7-8", 247.5), ("9", 248.57), ("10", 249.23),
            ("11", 249.5), ("12", 251.17), ("13-14", 252.2), ("15", 253.45), ("16-17", 254.45), ("18", 255.35), ("19", 257)]
    b = ""
    for i in range(16): b += T(X(P0+i)+21.5, 12, str(P0+i), 11.5, GREY) + f'<line x1="{X(P0+i)}" y1="18" x2="{X(P0+i)}" y2="98" stroke="#e4dfd2" stroke-width="1"/>'
    b += f'<line x1="{X(257)}" y1="18" x2="{X(257)}" y2="98" stroke="#e4dfd2" stroke-width="1"/>'
    s = 241.0
    for i, (n, en) in enumerate(ends):
        c = RUST if s < 246.9 else (BLUE if s < 254.4 else INK)
        y = 24 if i % 2 == 0 else 48
        w = X(en) - X(s)
        name = ("Classes " if "-" in n else "Class ") + n.replace("-", " and ")
        b += f'<a href="{to(int(n.split("-")[0]))}" aria-label="{name}"><rect x="{X(s)+1:.1f}" y="{y}" width="{w-2:.1f}" height="20" rx="3" fill="{c}"/>'
        b += T(X(s)+w/2, y+14.5, n, 11.5 if w > 24 else 10, "#fff", 600) + "</a>"
        s = en
    for n, a, z, c in (("Class 20 reads the first half again", 241, 247, RUST), ("Class 21 reads the second half again", 247, 257, BLUE)):
        b += R(round(X(a)+1, 1), 74, round(X(z)-X(a)-2, 1), 20, "#fff", c, 1.1, 3) + T((X(a)+X(z))/2, 88.5, n, 12, c, 600)
    return wide(700, 100, b, "A strip of the 16 printed pages, 241 to 256, showing which class covers which part of the text.")

# ---------- The words ----------

QUESTIONS = [
    ("Why do I keep going back to something that hurts me?", "What a craving is really looking for, and why shaming it never works.", "Classes 1 to 3"),
    ("Why can one comment ruin my whole day?", "Anger, approval, marriage, and why being disagreed with can feel like an attack on my life.", "Classes 4 to 6"),
    ("Why am I anxious or empty when my life looks fine?", "Anxiety as an alarm clock, and emptiness as a soul that is homesick.", "Classes 10, 12 and 20"),
    ("What are Gehinnom and Gan Eden really?", "A person's own life, seen without denial. Both of them can begin here.", "Classes 7 to 9, and 15"),
    ("Is Hashem punishing me?", "Why there is no revenge in Him, and what reward and punishment mean instead.", "Classes 13 and 14"),
    ("I learn and I daven. Why does nothing move me?", "The grief of not being moved, and why the maamar treats that grief as the start of healing.", "Classes 11 and 12"),
    ("My life came apart. Was it all for nothing?", "What a broken person can reach that light and comfort can't give him.", "Classes 15 to 17"),
    ("If I already found my way inside, why do I still need mitzvos?", "Why the maamar ends with an ordinary day, and calls that the main thing.", "Class 19"),
]

PATHS = [
    ["", "The middos of Amalek", "The head of Amalek"],
    ["How far it went", "It took over a part of me.", "It took the place of my \"I.\""],
    ["How you can tell", "It steps aside at a child's wedding, or in a crisis, and later it comes back.", "It never moves, in celebration or in crisis."],
    ["What it is like", "The sun is fine. Some of its rays went to the wrong places.", "The sun was replaced with one made of wax."],
    ["What heals it", "Seeing the truth. It hurts, and the pain loosens my grip.", "Hashem shines a light of His own, and the false self comes to an end."],
    ["How it can happen in this world", "Worries and losses, honest business, and a true accounting of the soul before davening.", "Everything I leaned on falls away. Or I feel the grief of understanding so much and not being moved."],
    ["The Gan Eden that matches it", "A light that I delight in.", "Hashem Himself."],
]

CLASSES = [
  ("The diagnosis", RUST, [
    ("Class 1", "pp. 241-242", "The seven nations inside you",
     "The maamar asks its question and then turns to Amalek and the seven nations of Canaan, which it reads as forces inside a person. Seven broken middos all draw their life from one false mindset. The feeling underneath a bad habit can be lifted up, and the behavior has to be buried.",
     "the cookie and the hundred-dollar bill"),
    ("Class 2", "pp. 242-243", "Two ways to feel alive",
     "Whatever we do with heat adds life to us, so giving up a craving feels like giving up life, and shaming it only drives it deeper. A tzaddik has the same longing. He takes it to the real source, and so he can use everything in the world without depending on it.",
     "Churchill in the wax museum"),
    ("Class 3", "pp. 243-244", "Food, money and closeness",
     "Two people do exactly the same thing. It touches one of them to the soul, and it barely touches the other. The maamar goes through the three strongest desires and shows da'as at work in each. The desires themselves are needed, and they come from Hashem.",
     "the slice of pizza that is Mashiach"),
    ("Class 4", "pp. 244-245", "Why a comment can feel like murder",
     "Da'as also shapes our sleep, our thoughts and what we remember. Then the maamar moves from what we chase to what we fight. If I feel alive only when people agree with me or admire me, then someone who disagrees is taking my life away.",
     "the two-year-old and New Zealand"),
    ("Classes 5 and 6", "pp. 245-246", "How much of me did it take?",
     "Class 5 brings all of this into daily life: the lion in the room, and the other person as a mirror. Class 6 reads the lines that divide Amalek into its middos, which take a part of a person, and its head, which takes his very sense of self. The rest of the maamar stands on this.",
     "the caterer's bill"),
  ]),
  ("The healing", BLUE, [
    ("Classes 7 and 8", "p. 247", "Gehinnom is a mirror",
     "A person makes his own Gehinnom out of what he thought, said and wanted. These hold on to the soul the way a wick holds a flame. Once the soul sees the truth, it wants only to go back to its source. Class 7 prepares for this with five points that take the terror out of the subject.",
     "the splinter and the doctor"),
    ("Class 9", "pp. 247-248", "The fire is my own",
     "What holds the soul back is the passion it put into things that were never really its life. The more heat there was, the deeper the pain. When the false pleasure is forgotten the soul is clean, and the person walks out.",
     "the eagle and the weights"),
    ("Class 10", "pp. 248-249", "It can happen here",
     "Now it turns out that all of this was about our own world. In His kindness, Hashem lets us go through it here, in what we are missing and in what confuses us. The substitutes stop working and the shell crumbles. The person inside it does not.",
     "the sailor on the ship"),
    ("Class 11", "p. 249", "Honest business, honest davening",
     "Money is not the problem, and business done honestly can purify a person. The same cleansing can happen before davening, when he takes a true accounting of how far his soul has come from home and lets himself feel it.",
     "the glass thrown at the bartender"),
    ("Class 12", "pp. 249-251", "When the false self took over",
     "This is the heaviest part of the maamar. What about a person who feels that nothing is wrong, because a false self is sitting where the real one should be? Even Gehinnom doesn't reach him. Hashem does, and no soul is ever lost.",
     "the sun made of wax"),
    ("Classes 13 and 14", "pp. 251-252", "Nobody is getting even with you",
     "The maamar turns to Gan Eden, and first it clears away a mistake. A king of flesh and blood takes an insult personally. Hashem does not take revenge, and He does not hand out trophies. What we do is itself the punishment or the reward.",
     "the spider in the palace"),
    ("Class 15", "pp. 252-253", "Two kinds of Gan Eden",
     "The first belongs to the tzaddik, who loves Hashem and delights in His light. The second belongs to someone whose life came apart, so that no light can satisfy him. This class asks why so many people today find themselves on the second path.",
     "tuna sandwiches for fifty years"),
    ("Classes 16 and 17", "pp. 253-254", "\"I want only You\"",
     "What does this person's Torah look like, if he isn't looking for a reward or even for a spiritual feeling? He keeps it because it is Hashem's will, and he wants Hashem. Only a baal teshuvah, who came from so far away, can reach this.",
     "the robot that gives hugs"),
  ]),
  ("The answer", INK, [
    ("Class 18", "pp. 254-255", "One hour",
     "The maamar comes back to its opening line and reads it again, word by word. Sha'ah, an hour, is also a turn and a delight. A single turn to Hashem Himself is worth more than all the levels of light put together, and the turn is not even an inch.",
     "the sun in the living room"),
    ("Class 19", "pp. 251-256", "And good deeds",
     "The class first reviews Gan Eden through a second, shorter version of the text. Then comes the last question. If teshuvah already brought me to the source, why come back? Because light needs a vessel, and Hashem wanted a home here.",
     "the peasant in the king's palace"),
  ]),
  ("The whole maamar again", STONE, [
    ("Class 20", "pp. 241-246", "The first half, straight through",
     "The diagnosis is read again from the beginning, with a simple translation and short explanations, so that a person can hold all of it in his mind at once.",
     "the man on the ventilator"),
    ("Class 21", "pp. 247-256", "The second half, straight through",
     "The healing and the answer are read in the same way, up to the last words of the maamar.",
     "the houses and the fire insurance"),
  ]),
]

WORDS = [
    ("Da'as", "Usually \"knowledge.\" Here it is the deep sense of where my life comes from, and the feeling of being alive."),
    ("Amalek", "The false da'as, which ties the soul to a substitute. Haman came from Amalek, so he stands for the same thing."),
    ("Middos", "Character traits, or emotions. Each one is a ray of the soul."),
    ("Kelipah", "A shell. Whatever covers over holiness and pretends to have a life of its own."),
    ("Gehinnom", "What we usually call hell. In the maamar, it is the pain of seeing my own life without denial."),
    ("Gan Eden", "Paradise. The closeness to Hashem that was inside my mitzvos the whole time."),
    ("Yesh", "\"Something.\" Being a separate somebody, even a very good one."),
    ("Ayin", "\"No-thing.\" The place where I am not holding on to a separate self, and there is only Hashem."),
    ("Bittul", "Letting go of the separate self. The maamar treats it as the soul's natural state, and as a relief."),
    ("Teshuvah", "Return. Here it is a full turn to Hashem Himself, and it comes out of real grief over the distance."),
    ("Tzaddik, baal teshuvah", "The tzaddik never left home. The baal teshuvah left, felt the distance, and came back."),
    ("Avodah", "Serving Hashem, above all in davening and in the work a person does on himself."),
]

RECAP = ["Everyone wants to feel alive.", "Da'as decides where we look for it.", "Lift up the need, and stop the behavior.", "A craving can take a part of me, or my whole \"I.\"",
         "Gehinnom is my own life without denial, and it can begin here.", "No soul is lost, and nobody is getting even with me.", "One hour is one turn to Hashem Himself.", "Good deeds bring that turn home."]

# The page in order. A heading also has the id of its section.
BLOCKS = [
    ("h", "Why can't I stop?", "why"),
    ("p", "A person knows that a habit is hurting him. He makes a decision, and he means every word of it. Ten minutes later he is back. Someone else has a good job and a nice family, and one remark from his wife ruins his whole evening. A third person has everything he ever wanted, and there is an emptiness in him that he can't explain to anyone."),
    ("p", "About two hundred years ago the Mitteler Rebbe, Rabbi DovBer of Lubavitch, said a maamar that explains all three of them. Under the craving, the anger and the emptiness there is a soul that wants to feel its own life. Somewhere along the way it learned to look for that feeling in food, in money, in being right or in being admired. The maamar shows how this happens, how deep it can go, and how a person heals from it."),
    ("p", "It uses the oldest words we have: Amalek, Gehinnom, Gan Eden. In this maamar each of them is something that goes on inside a person, and that can begin today."),
    ("maamar", {
        "he": "יָפֶה שָׁעָה אַחַת בִּתְשׁוּבָה וּמַעֲשִׂים טוֹבִים בָּעוֹלָם הַזֶּה מִכָּל חַיֵּי הָעוֹלָם הַבָּא.",
        "en": '"Better is one hour of teshuvah and good deeds in this world than all the life of the World to Come."',
        "source": 'The Mishnah in Pirkei Avos that the maamar opens with',
    }),
    ("p", "The Mishnah puts one hour here on one side of the scale and all of eternity on the other, and the hour is worth more. The maamar asks how that can be. Then it leaves the question open for almost its whole length, because everything in between is needed for the answer."),
    ("h", "Is this maamar for you?", "for-you"),
    ("cards", QUESTIONS),
    ("h", "The one idea behind everything", "one-idea"),
    ("p", "Everybody wants to feel alive. Hashem put that longing in us, and the maamar never asks anyone to give it up. The only question is where it gets pointed, and what does the pointing is da'as. The word usually means knowledge. Here it means the deep sense of \"this is my life.\" It works like a matchmaker, introducing the soul to something and saying, \"Here is where you will feel it.\""),
    ("figure", fig_fork),
    ("p", "When da'as points at a substitute, the maamar calls it Amalek. It is the battery behind all of our broken middos (character traits), which are the seven nations. When the same longing is pointed at Hashem, the maamar calls it the da'as of holiness. That is why a tzaddik can be called the biggest addict in the world. He wants to feel alive more than anyone does, and he knows where life comes from."),
    ("p", "The maamar's picture for this is the sun and its rays. The soul is the sun, and every feeling and interest is one ray of it. A person who sends a ray into his supper can enjoy it, and he can also do without it. The trouble starts when da'as puts the whole sun into one ray."),
    ("figure", fig_sun),
    ("p", "This changes what we do about a craving. Telling a man on a ventilator to be strong and unplug it will not work, and shaming him will not work either. First he has to be taught to breathe on his own, and that is what the maamar sets out to do."),
    ("h", "The whole maamar on one page", "map"),
    ("p", "Follow the arrows from the top. The maamar asks a question, leaves it, goes down two paths, and comes back to the line it started with."),
    ("figure", fig_map),
    ("h", "Walking through the map", "walk"),
    ("q", "The diagnosis: Classes 1 to 6"),
    ("p", "Before the maamar can say what one hour of teshuvah is worth, it has to show what a person is coming back from. So it turns first to Amalek and the seven nations of Canaan. The seven are broken middos. Each of them is a good energy that went wrong, such as love that keeps accounts, or humility that is used to make someone else feel guilty. Since a feeling is only a ray of the soul, the feeling can be brought back to its source, even when what it made us do has to be thrown into the sea."),
    ("p", "What keeps the middos from changing is the da'as behind them. The maamar follows it into the places where we all live: the supper table, the office, the marriage, the argument and the need for a compliment."),
    ("q", "How much did it take? Classes 5 and 6"),
    ("p", "A man has hated someone for years. Then he marries off a child, the other man walks in, and he pulls him into the dance and means it. The hatred was real, but it had only a part of him. Another man is marrying off his child and is ready to take the caterer to court over $300. Nothing reaches him, because the craving has become the only self he has. These are the two levels of Amalek, and the maamar gives each one its own path of healing."),
    ("chart", PATHS),
    ("q", "The healing: Classes 7 to 14"),
    ("p", "Many of us grew up with a Gehinnom that waits somewhere for people who did wrong. The maamar says that a person makes it himself. It is his own life seen without denial, and the fire in it is the passion that he once put into the wrong things. It hurts for as long as he is holding on. It can also happen in this world, through our worries and losses and through an honest look at ourselves, and the maamar calls this Hashem's kindness."),
    ("p", "On the second path a person feels no pain at first, since the one who should have felt it was replaced. There Hashem Himself brings the false self to an end. This is the heaviest part of the maamar, and it comes with a promise that no soul is ever lost. What ends is the false self, and the person is meant to live. Anyone who feels that he does not want to live should tell someone he trusts and get help right away."),
    ("q", "Two kinds of Gan Eden: Classes 15 to 17"),
    ("p", "Each path has its own Gan Eden. In the first, a person delights in Hashem's light. He is healthy and he loves his life, and the delight goes as deep as whatever he put into his mitzvos. In the second there is someone whom no light can comfort anymore, and he wants only Hashem Himself. The maamar explains the difference with the sun."),
    ("figure", fig_light),
    ("q", "The answer: Classes 18 and 19"),
    ("p", "Now the maamar can go back to its first line. The Hebrew word for an hour, sha'ah, is related to a word for turning and to a word for delight. One hour of teshuvah is one turn to Hashem Himself. However many levels of light you add together, they don't come to that. And the turn can be made only here, because only in this world can a person get far enough from home to miss it."),
    ("p", "Then it asks one last question. If teshuvah already brings a person to Hashem Himself, why does the Mishnah add \"and good deeds\"? The maamar answers that light needs a vessel. Hashem wanted a home in this world, so the person who ran all the way to Him has to come back and bring it with him, into tefillin, into a brachah on an apple, and into a ball game with his child at 4:45 in the afternoon."),
    ("figure", fig_loop),
    ("h", "Why now?", "why-now"),
    ("p", "People today have a great deal of comfort, and many of them are in pain. In earlier generations the struggle to survive covered up what the soul was missing. When that struggle eases, the soul can be heard, and it is homesick. This is one reason why a person can have everything he wanted and still be anxious, and why the old comforts don't work for him."),
    ("p", "The maamar has words for this. Someone who is fighting an addiction, living with anxiety, working on a marriage, or keeping mitzvos without feeling anything will find himself described here in detail and without contempt. It speaks just as much to a person whose life is going well, because all of us have something that we treat as our oxygen."),
    ("h", "Class by class", "class-by-class"),
    ("p", "Each write-up has the full Hebrew text of its part of the maamar with a translation, and an explanation under every few lines. This is what each one covers. The strip shows where it falls in the 16 printed pages. Class 19 also reviews pages 251 to 254, which the edition prints in two versions."),
    ("figure", fig_pages),
    ("classes", CLASSES),
    ("h", "Where the maamar comes from", "source"),
    ("p", "Rabbi DovBer (1773-1827), known as the Mitteler Rebbe, was the second Rebbe of Chabad, and the son and successor of the Alter Rebbe. He was the first Rebbe to live in the town of Lubavitch. In 1826 he was arrested on false charges, and he was freed on 10 Kislev. The maamar is printed in Maamarei Admur HaEmtzai, Kuntreisim, pages 241 to 256."),
    ("p", "Rabbi YY Jacobson taught it in a series of 21 classes at TheYeshiva.net, which began just before the 200th anniversary of that release. He has said that he hopes it will become the basic manual for understanding pain, addiction and healing."),
    ("h", "Words you will meet", "words"),
    ("words", WORDS),
    ("h", "How to use the write-ups", "how-to-use"),
    ("p", "The best way is to start with Class 1 and go in order, because each class builds on the one before it. Every write-up opens with a short review of what came earlier, so you can also put it down and come back to it."),
    ("p", "If one of the questions at the beginning is yours, you can go straight to its classes. If you want the entire maamar with only short explanations, read Classes 20 and 21, which go through it from the first word to the last."),
    ("p", "Some of it may touch you closely. Go slowly there, and stay with one line for as long as you need. The maamar was written about the person who is reading it."),
    ("h", "The maamar in eight lines", "eight-lines"),
    ("list", RECAP),
]
