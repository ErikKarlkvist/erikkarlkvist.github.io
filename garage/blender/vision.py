# Visionen av garaget. Körs av build_garage.py (exec i samma namnrymd) när --vision anges,
# efter att stommen (väggar, golv, tak, fönster, port) är byggd och nulägets inredning tagits bort.
# Allt här är ett förslag: mått på stommen är verkliga, inredningen är en idéskiss.

V = dict(
    birch=pine_mat("FuruBjork", (0.82, 0.70, 0.50)), oak=pine_mat("FuruEk", (0.60, 0.42, 0.22)),
    charcoal=simple("Antracit", (0.06, 0.065, 0.07), 0.5), green=simple("KontorGron", (0.07, 0.19, 0.15), 0.6),
    screen=emit_mat("Skarm", (0.25, 0.45, 0.8), 1.5), rug=simple("KontorMatta", (0.55, 0.50, 0.42), 1.0, bump=0.5, bump_scale=200),
    partition=simple("Mellanvagg", (0.07, 0.19, 0.15), 0.6),   # eget material så att appen kan byta det
    plant=simple("Vaxt", (0.10, 0.35, 0.12), 0.7), duct=simple("Spirror", (0.70, 0.72, 0.74), 0.3, 1.0),
)

# ---------------------------------------------------------------- hjälpare
def caster(x, y, z0):
    cyl("Lankhjul", (x, y, z0 + 0.04), 0.04, 0.03, M["rubber"], rot=(0, math.pi / 2, 0), seg=16)
    bb("Lankhjul_gaffel", x - 0.025, x + 0.025, y - 0.03, y + 0.03, z0 + 0.06, z0 + 0.1, M["alu"])

def cart(name, x0, x1, y0, y1, z0, h, body, top, drawers=3, front="x+"):
    """Rullvagn: stomme på fyra länkhjul, skiva och lådfronter på vald sida."""
    for x in (x0 + 0.07, x1 - 0.07):
        for y in (y0 + 0.07, y1 - 0.07):
            caster(x, y, z0)
    bb(name + "_stomme", x0, x1, y0, y1, z0 + 0.1, z0 + h - 0.04, body)
    bb(name + "_skiva", x0 - 0.02, x1 + 0.02, y0 - 0.02, y1 + 0.02, z0 + h - 0.04, z0 + h, top)
    dh = (h - 0.2) / drawers
    for i in range(drawers):
        za = z0 + 0.12 + i * dh; zb = za + dh - 0.015; zh = zb - 0.05
        if front == "x+":
            bb(name + "_lada", x1, x1 + 0.012, y0 + 0.01, y1 - 0.01, za, zb, top)
            tube(name + "_handtag", (x1 + 0.03, y0 + 0.15, zh), (x1 + 0.03, y1 - 0.15, zh), 0.006, M["alu"])
        elif front == "x-":
            bb(name + "_lada", x0 - 0.012, x0, y0 + 0.01, y1 - 0.01, za, zb, top)
            tube(name + "_handtag", (x0 - 0.03, y0 + 0.15, zh), (x0 - 0.03, y1 - 0.15, zh), 0.006, M["alu"])
        else:
            bb(name + "_lada", x0 + 0.01, x1 - 0.01, y0 - 0.012, y0, za, zb, top)
            tube(name + "_handtag", (x0 + 0.15, y0 - 0.03, zh), (x1 - 0.15, y0 - 0.03, zh), 0.006, M["alu"])
    return z0 + h

def outlet(wall, a, z, off=0.0):
    """Dubbelt eluttag. wall: L (vänster), R (höger), B (bakvägg). a = läge längs väggen, off = utstick från väggen."""
    if wall == "L":
        bb("Eluttag", off, off + 0.012, a - 0.075, a + 0.075, z - 0.04, z + 0.04, M["white"], bevel=0.003)
        for d in (-0.035, 0.035):
            cyl("Eluttag_hal", (off + 0.013, a + d, z), 0.02, 0.004, M["grey"], rot=(0, math.pi / 2, 0), seg=16)
    elif wall == "R":
        bb("Eluttag", W - off - 0.012, W - off, a - 0.075, a + 0.075, z - 0.04, z + 0.04, M["white"], bevel=0.003)
        for d in (-0.035, 0.035):
            cyl("Eluttag_hal", (W - off - 0.013, a + d, z), 0.02, 0.004, M["grey"], rot=(0, math.pi / 2, 0), seg=16)
    else:
        bb("Eluttag", a - 0.075, a + 0.075, L - off - 0.012, L - off, z - 0.04, z + 0.04, M["white"], bevel=0.003)
        for d in (-0.035, 0.035):
            cyl("Eluttag_hal", (a + d, L - off - 0.013, z), 0.02, 0.004, M["grey"], rot=(math.pi / 2, 0, 0), seg=16)

BOXLIDS = [M["blue"], M["yellow"], V["charcoal"], M["green"], M["orange"]]
def shelf_unit(name, y0, y1, depth, h, levels, wood=0):
    """Lagerhylla mot vänsterväggen med plastbackar på varje plan. wood = antal plan nedifrån som fylls med ved."""
    nb = max(1, round((y1 - y0) / 0.72))
    for k in range(nb + 1):
        y = y0 + k * (y1 - y0) / nb
        for x in (0.02, depth):
            bb(name + "_stolpe", x - 0.015, x + 0.015, y - 0.015, y + 0.015, 0, h, V["charcoal"])
    sp = (h - 0.1) / levels
    for i in range(levels):
        z = 0.1 + i * sp
        bb(name + "_plan", 0.01, depth + 0.01, y0, y1, z, z + 0.02, V["birch"])
        if i < wood:      # vedtrave med ändträet utåt, luft mot väggen
            zz = z + 0.02
            while zz < z + sp - 0.1:
                y = y0 + 0.03 + random.uniform(0, 0.03); rmax = 0.04
                while y < y1 - 0.1:
                    r = random.uniform(0.035, 0.06)
                    ln = random.uniform(0.3, 0.36)
                    cyl("Ved", (depth - 0.02 - ln / 2, y + r, zz + r), r, ln, M["bark"],
                        rot=(random.uniform(-0.05, 0.05), math.pi / 2 + random.uniform(-0.05, 0.05), 0), seg=random.choice([3, 4, 5, 10, 12]), cap_mat=M["endgrain"])
                    y += 2 * r * 0.97; rmax = max(rmax, r)
                zz += 2 * rmax * 0.85
            continue
        bw = 0.32; y = y0 + 0.04
        while y + bw < y1 - 0.02:
            bh = min(sp - 0.09, random.choice([0.2, 0.26, 0.3]))
            if random.random() < 0.9:
                bb("Back", 0.05, depth - 0.03, y, y + bw, z + 0.02, z + 0.02 + bh, M["ltgrey"], bevel=0.012)
                bb("Back_lock", 0.04, depth - 0.02, y - 0.008, y + bw + 0.008, z + 0.02 + bh, z + 0.045 + bh, random.choice(BOXLIDS), bevel=0.008)
            y += bw + 0.03

def panel(x, y):
    bb("Lysror_ram", x - 0.6, x + 0.6, y - 0.16, y + 0.16, H - 0.02, H, M["lamp_body"])
    bb("Lysror_panel", x - 0.58, x + 0.58, y - 0.14, y + 0.14, H - 0.026, H - 0.02, M["lamp"], bevel=0)

def duct(p1, p2, r=0.04):
    tube("Spirror", p1, p2, r, V["duct"], seg=20)

def blast_gate(p):
    box("Spjall", p, (0.12, 0.12, 0.03), M["alu"])

# ---------------------------------------------------------------- belysning: LED-paneler
for x, y in [(1.0, 5.5), (2.8, 5.5), (1.0, 6.9), (2.8, 6.9), (1.9, 8.7), (1.9, 1.2), (1.9, 3.0)]:
    panel(x, y)

# ---------------------------------------------------------------- lister: golvsockel och taklist runt hela rummet
for n, x0, x1, y0, y1 in [("V", 0, 0.012, 0, PY), ("H", W - 0.012, W, 0, PY), ("F1", 0, DOOR[0] - 0.08, 0, 0.012), ("F2", DOOR[1] + 0.08, W, 0, 0.012)]:
    bb("Sockel_" + n, x0, x1, y0, y1, 0, 0.07, M["white"], bevel=0.003)
for n, x0, x1, y0, y1 in [("V", 0, 0.012, PY, L), ("H", W - 0.012, W, PY, L), ("B", 0, W, L - 0.012, L)]:
    bb("Sockel_p" + n, x0, x1, y0, y1, PZ, PZ + 0.07, M["white"], bevel=0.003)
for n, x0, x1, y0, y1 in [("V", 0, 0.025, 0, PY), ("H", W - 0.025, W, 0, PY), ("F", 0, W, 0, 0.025)]:
    bb("Taklist_" + n, x0, x1, y0, y1, H - 0.035, H, M["white"], bevel=0.008)

# ---------------------------------------------------------------- framdel (betong): sidodörr, hyllor med backar, virkesställ
# dörr där veden står i dag (öppningen är höjd till 2,0 m)
for ya, yb in ((NICHE[0], NICHE[0] + 0.04), (NICHE[1] - 0.04, NICHE[1])):
    bb("Sidodorr_karm", W, W + 0.1, ya, yb, 0, 2.0, M["white"])
bb("Sidodorr_karm_o", W, W + 0.1, NICHE[0], NICHE[1], 1.96, 2.0, M["white"])
bb("Sidodorr_blad", W + 0.04, W + 0.085, NICHE[0] + 0.04, NICHE[1] - 0.04, 0.015, 1.96, M["white"], bevel=0.003)
bb("Sidodorr_troskel", W, W + 0.1, NICHE[0], NICHE[1], 0, 0.015, V["oak"])
tube("Sidodorr_handtag1", (W + 0.04, NICHE[0] + 0.1, 1.02), (W - 0.01, NICHE[0] + 0.1, 1.02), 0.009, M["alu"])
tube("Sidodorr_handtag2", (W - 0.01, NICHE[0] + 0.1, 1.02), (W - 0.01, NICHE[0] + 0.22, 1.02), 0.009, M["alu"])
# lagerhyllor med backar längs vänsterväggen
shelf_unit("Lagerhylla", 0.98, 2.4, 0.5, 2.0, 5, wood=2)   # veden på de två nedersta planen, nära porten
shelf_unit("Lagerhylla_fonster", 2.5, 3.62, 0.45, 1.05, 3)
# virkesställ på högerväggen. Nedersta armen sitter så högt att hela skivor (1220 x 2440) står på högkant under,
# och framför skivorna står högtryckstvätten och träfräsen. Cykeln ska inte stå i garaget på sikt.
RACK = (1.38, 1.67, 1.96)
for y in (1.9, 3.1, 4.3):
    bb("Virkesstall_stolpe", W - 0.045, W - 0.005, y - 0.02, y + 0.02, 0.3, 2.15, V["charcoal"])
    for z in RACK:
        bb("Virkesstall_arm", W - 0.45, W - 0.005, y - 0.015, y + 0.015, z - 0.04, z, V["charcoal"])
for z in RACK:
    x = W - 0.43; zz = z
    for i in range(random.randint(6, 9)):
        w = random.choice([0.07, 0.095, 0.12, 0.145]); t = random.choice([0.022, 0.045])
        if x + w > W - 0.02:
            x = W - 0.43; zz += 0.047
        if zz + t > z + 0.2: break
        ln = random.uniform(2.3, 2.75)
        box("Virke", (x + w / 2, 3.1 + random.uniform(-0.05, 0.05), zz + t / 2), (w, ln, t), random.choice([M["pine"], M["pine"], V["oak"], V["birch"]]), bevel=0.002)
        x += w + 0.008
# hela skivor på högkant under virkesstället, på två reglar och lätt lutade mot väggen
WF = W - 0.16
for y in (2.2, 3.7):
    bb("Skivor_regel", W - 0.2, W - 0.02, y - 0.03, y + 0.03, 0, 0.045, M["pine"])
for i, m in enumerate([V["birch"], V["birch"], M["white"], V["birch"], V["oak"], V["birch"]]):
    box("Skiva", (W - 0.045 - i * 0.02, 2.94, 0.045 + 0.61), (0.016, 2.44, 1.22), m, rot=(0, 0.02, 0), bevel=0.002)
# högtryckstvätt framför skivorna
bb("Hogtryck", WF - 0.42, WF - 0.08, 1.8, 2.14, 0.05, 0.72, M["grey"], bevel=0.06)
bb("Hogtryck_topp", WF - 0.39, WF - 0.11, 1.83, 2.11, 0.72, 0.82, M["yellow"], bevel=0.03)
for y in (1.8, 2.14):
    cyl("Hogtryck_hjul", (WF - 0.14, y, 0.09), 0.09, 0.04, M["rubber"], rot=(math.pi / 2, 0, 0), seg=20)
tube("Hogtryck_handtag", (WF - 0.1, 1.86, 0.82), (WF - 0.1, 1.86, 1.0), 0.012, M["alu"])
tube("Hogtryck_handtag", (WF - 0.1, 2.08, 0.82), (WF - 0.1, 2.08, 1.0), 0.012, M["alu"])
tube("Hogtryck_handtag", (WF - 0.1, 1.86, 1.0), (WF - 0.1, 2.08, 1.0), 0.012, M["alu"])
torus("Hogtryck_slang", (WF - 0.43, 1.97, 0.45), 0.13, 0.018, M["rubber"], rot=(0, math.pi / 2, 0))
# träfräsen på rullvagn under virkesstället (rullas fram när den används)
tz = cart("Frasvagn", WF - 0.6, WF - 0.06, 2.5, 3.3, 0, 0.78, V["charcoal"], V["birch"], 2, "x-")
bb("Fras_bord", WF - 0.6, WF - 0.06, 2.52, 3.28, tz, tz + 0.03, M["ltgrey"])
bb("Fras_anhall", WF - 0.2, WF - 0.16, 2.55, 3.25, tz + 0.03, tz + 0.15, M["alu"])
cyl("Fras_stal", (WF - 0.3, 2.9, tz + 0.06), 0.02, 0.06, M["steel_dark"], seg=16)
# trädgårdsredskap på pilastern vid porten, gräsklipparen i hörnet, högskåp för färg och kemikalier
bb("Redskapsskena", W - 0.29, W - 0.27, 1.0, 1.62, 1.72, 1.78, M["alu"])
for i, (y, head) in enumerate([(1.2, "pine"), (1.38, "steel_dark"), (1.55, "green")]):
    tube("Redskap_skaft", (W - 0.33, y, 0.45), (W - 0.33, y, 1.75), 0.014, M["pine"])
    bb("Redskap_huvud", W - 0.36, W - 0.3, y - 0.07, y + 0.07, 0.3, 0.47, M[head], bevel=0.01)
bb("Grasklippare", 0.1, 0.6, 0.15, 0.85, 0.08, 0.38, M["red"], bevel=0.05)
for (x, y) in [(0.1, 0.2), (0.6, 0.2), (0.1, 0.8), (0.6, 0.8)]:
    cyl("Klippare_hjul", (x, y, 0.09), 0.09, 0.04, M["rubber"], rot=(0, math.pi / 2, 0))
tube("Klippare_handtag", (0.35, 0.2, 0.38), (0.35, 0.06, 1.0), 0.012, M["steel_dark"])
bb("Skap_farg", 0.02, 0.47, 3.72, 4.5, 0.08, 2.05, V["charcoal"])
for i in range(2):
    ya = 3.725 + i * 0.39
    bb("Skap_farg_dorr", 0.47, 0.488, ya, ya + 0.385, 0.1, 2.04, V["birch"])
    tube("Skap_farg_handtag", (0.5, ya + (0.34 if i == 0 else 0.045), 0.95), (0.5, ya + (0.34 if i == 0 else 0.045), 1.25), 0.006, M["alu"])

# ---------------------------------------------------------------- verkstad (parkett): rullbara bänkar och vagnar
# kap- och gersåg på vagn under fönstret
tz = cart("Kapvagn", 0.05, 0.65, 4.75, 5.95, PZ, 0.9, V["charcoal"], V["birch"], 2, "x+")
bb("Kapsag_bas", 0.15, 0.58, 5.1, 5.6, tz, tz + 0.06, M["ltgrey"])
cyl("Kapsag_klinga", (0.38, 5.35, tz + 0.27), 0.13, 0.05, M["grey"], rot=(0, math.pi / 2, 0.3))
bb("Kapsag_motor", 0.22, 0.35, 5.25, 5.45, tz + 0.3, tz + 0.45, M["teal"], bevel=0.03)
# verktygsvagn och hyvelvagn
cart("Verktygsvagn", 0.05, 0.6, 6.2, 7.0, PZ, 0.95, M["red"], V["charcoal"], 5, "x+")
tz = cart("Hyvelvagn", 0.05, 0.6, 7.06, 7.66, PZ, 0.75, V["charcoal"], V["birch"], 2, "x+")
bb("Hyvel_kropp", 0.1, 0.55, 7.12, 7.6, tz, tz + 0.3, M["blue"], bevel=0.03)
bb("Hyvel_bord", 0.08, 0.57, 7.08, 7.64, tz + 0.3, tz + 0.34, M["ltgrey"])
# stor rullbar arbetsbänk mitt i rummet, bordssågen på egen vagn i samma höjd
tz = cart("Arbetsbank", 1.55, 2.3, 5.6, 7.05, PZ, 0.9, V["charcoal"], V["birch"], 3, "x+")
bb("Arbetsbank_skiva2", 1.53, 2.32, 5.58, 7.07, tz, tz + 0.03, V["birch"])
bb("Skruvstad", 1.5, 1.56, 6.7, 6.95, tz - 0.12, tz + 0.03, M["steel_dark"])
bb("Vinkelhake", 1.9, 2.15, 6.0, 6.03, tz + 0.03, tz + 0.035, M["alu"])
bb("Skruvdragare", 1.7, 1.78, 6.4, 6.6, tz + 0.03, tz + 0.1, M["teal"], bevel=0.02)
sz = cart("Sagvagn", 1.55, 2.3, 4.85, 5.5, PZ, 0.6, V["charcoal"], V["birch"], 2, "x+")
bb("Bordssag_kropp", 1.62, 2.23, 4.9, 5.45, sz, sz + 0.27, M["yellow"], bevel=0.02)
bb("Bordssag_bord", 1.56, 2.29, 4.86, 5.49, sz + 0.27, sz + 0.3, M["alu"], bevel=0.003)
bb("Bordssag_anhall", 2.15, 2.2, 4.84, 5.51, sz + 0.3, sz + 0.36, M["alu"])
bb("Bordssag_klingskydd", 1.9, 1.93, 5.05, 5.3, sz + 0.3, sz + 0.37, M["ltgrey"])
# verktygsvägg med lister (french cleat)
bb("Verktygsvagg", 0, 0.018, 6.25, 7.66, 1.1, 2.05, V["birch"])
for z in (1.25, 1.45, 1.65, 1.85):
    bb("Verktygsvagg_list", 0.018, 0.036, 6.25, 7.66, z, z + 0.05, V["birch"])
for k in range(7):
    y = 6.35 + k * 0.09
    bb("Tving_skena", 0.04, 0.052, y, y + 0.02, 1.9 - 0.45 - (k % 3) * 0.12, 1.9, M["galv"])
    bb("Tving_back", 0.04, 0.14, y - 0.01, y + 0.03, 1.84, 1.9, M["orange"] if k % 2 else M["black"])
bb("Vattenpass", 0.04, 0.065, 7.05, 7.6, 1.72, 1.78, M["yellow"])
box("Fogsvans", (0.045, 7.3, 1.52), (0.004, 0.5, 0.12), M["steel_dark"])
bb("Verktygshylla", 0.036, 0.2, 7.0, 7.62, 1.3, 1.318, V["birch"])
for i, y in enumerate((7.08, 7.25, 7.42)):
    bb("Maskin", 0.05, 0.18, y, y + 0.12, 1.318, 1.318 + 0.14, [M["teal"], M["yellow"], M["green"]][i], bevel=0.02)

# högskåp längs högerväggen mellan pilastrarna: stängd förvaring
cy0, cy1, cz0, cz1 = 5.37, 7.71, PZ + 0.07, PZ + 2.0
bb("Hogskap_stomme", W - 0.5, W - 0.01, cy0, cy1, cz0, cz1, V["charcoal"])
bb("Hogskap_sockel", W - 0.47, W - 0.01, cy0, cy1, PZ, cz0, V["charcoal"])
n = 4; dw = (cy1 - cy0) / n
for i in range(n):
    ya = cy0 + i * dw + 0.003; yb = ya + dw - 0.006
    bb("Hogskap_dorr_n", W - 0.518, W - 0.5, ya, yb, cz0 + 0.003, cz0 + 0.86, V["birch"])
    bb("Hogskap_dorr_o", W - 0.518, W - 0.5, ya, yb, cz0 + 0.866, cz1 - 0.003, V["birch"])
    yh = yb - 0.05 if i % 2 == 0 else ya + 0.05
    tube("Hogskap_handtag", (W - 0.535, yh, cz0 + 0.62), (W - 0.535, yh, cz0 + 0.82), 0.006, M["alu"])
    tube("Hogskap_handtag", (W - 0.535, yh, cz0 + 0.92), (W - 0.535, yh, cz0 + 1.2), 0.006, M["alu"])

# ---------------------------------------------------------------- punktutsug: dammsugare med cyklon och rör i taket
dx_, dy_ = W - 0.3, 4.77
for x in (W - 0.47, W - 0.1):
    for y in (4.63, 4.92):
        caster(x, y, PZ)
bb("Dammsugare_under", W - 0.52, W - 0.05, 4.6, 4.95, PZ + 0.1, PZ + 0.4, M["ltgrey"], bevel=0.03)
bb("Dammsugare_over", W - 0.51, W - 0.06, 4.61, 4.94, PZ + 0.4, PZ + 0.56, M["black"], bevel=0.04)
bb("Dammsugare_las", W - 0.525, W - 0.52, 4.72, 4.82, PZ + 0.44, PZ + 0.5, M["green"])
cyl("Cyklon_tunna", (dx_, dy_, PZ + 0.78), 0.15, 0.42, M["ltgrey"], seg=32)
cyl("Cyklon_kon", (dx_, dy_, PZ + 1.14), 0.06, 0.3, M["alu"], r2=0.13, seg=32)
ZD = 2.16                                   # rörens höjd, strax under taket
duct((dx_, dy_, PZ + 1.29), (dx_, dy_, ZD))
duct((dx_ - 0.03, dy_, ZD), (dx_ - 0.03, 7.6, ZD))          # stam längs högerväggen ovanför skåpen
duct((dx_, 5.2, ZD), (1.92, 5.2, ZD))                        # gren till bordssågen
duct((1.92, 5.2, ZD), (1.92, 5.2, 1.95))
blast_gate((1.92, 5.2, 1.93))
curve("Sugslang_sag", [(1.92, 5.2, 1.9), (1.95, 5.2, 1.5), (2.1, 5.22, 1.15), (2.05, 5.3, 0.98), (1.95, 5.3, sz + 0.37)], 0.025, M["hose"])
duct((dx_, 6.14, ZD), (0.07, 6.14, ZD))                      # gren tvärs över till vänsterväggen
duct((0.07, 6.14, ZD), (0.07, 6.14, 1.12))
blast_gate((0.07, 6.14, 1.1))
duct((1.92, 6.14, ZD), (1.92, 6.14, 2.0))                    # uttag över arbetsbänken
blast_gate((1.92, 6.14, 1.98))
curve("Sugslang_vagg", [(0.07, 6.14, 1.08), (0.12, 6.14, 0.8), (0.3, 6.1, 0.55), (0.62, 6.08, 0.6), (0.66, 6.08, 0.95)], 0.02, M["hose"])

# ---------------------------------------------------------------- el: uttag i bänkhöjd, kanal längs väggen, takuttag över bänken
for y in (4.66, 6.12, 7.4):
    outlet("L", y, PZ + 1.0)
tube("Elkanal_V", (0.012, 4.6, PZ + 1.06), (0.012, 7.68, PZ + 1.06), 0.009, M["white"], seg=8)
outlet("R", 5.16, PZ + 1.1, off=0.27)         # på mellersta pilastern
outlet("R", 4.77, PZ + 0.3)                    # till dammsugaren
outlet("L", 0.55, 1.1); outlet("L", 3.68, 1.1)
outlet("R", 1.06, 1.1, off=0.27)               # på pilastern vid porten
bb("Takuttag", 1.3, 1.5, 6.3, 6.5, H - 0.12, H, M["yellow"], bevel=0.03)
curve("Takuttag_kabel", [(1.4, 6.4, H - 0.12), (1.42, 6.4, 1.8), (1.5, 6.38, 1.55), (1.55, 6.36, 1.5)], 0.006, M["black"])
bb("Takuttag_dosa", 1.52, 1.62, 6.32, 6.4, 1.42, 1.52, M["yellow"], bevel=0.01)

# ---------------------------------------------------------------- inbyggt kontor vid fönstret i bakväggen
py0, py1 = 7.72, 7.80                       # glasad mellanvägg i linje med bakre pilastern
bb("Kontorsvagg_overstycke", 0, W - 0.27, py0, py1, 2.1, H, M["plaster"], bevel=0)
bb("Kontorsvagg_fyllning", 3.5, W - 0.27, py0, py1, PZ, 2.1, M["plaster"], bevel=0)
# Väggfältet x 0-2,6 finns i fyra utformningar. Alla byggs och exporteras som egna objekt (MV1_ ... MV4_)
# så att appen kan växla mellan dem; renderingen visar den som väljs med --mellanvagg (1 om inget anges).
def mv(k, name, *a, **kw):
    return bb(f"MV{k}_{name}", *a, **kw)
# 1: bröstning med glas ovanför, ekstolpar
mv(1, "brostning", 0, 2.6, py0, py1, PZ, 1.0, V["partition"])
for x in (0.0, 1.275, 2.55):
    mv(1, "stolpe", x, x + 0.05, py0, py1, 1.0, 2.1, V["oak"])
mv(1, "bank", 0, 2.6, py0 - 0.01, py1 + 0.01, 1.0, 1.03, V["oak"])
mv(1, "glas", 0.05, 2.55, py0 + 0.035, py0 + 0.043, 1.03, 2.1, M["glass"], bevel=0)
# 2: industriglas, svarta stålprofiler i rutnät med låg tät sockel
mv(2, "sockel", 0, 2.6, py0, py1, PZ, 0.7, V["partition"])
for i in range(5):
    x = i * (2.6 - 0.04) / 4
    mv(2, "profil", x, x + 0.04, py0 + 0.015, py1 - 0.015, 0.7, 2.1, M["steel_dark"], bevel=0.002)
for z in (0.7, 1.17, 1.63, 2.06):
    mv(2, "sprojs", 0, 2.6, py0 + 0.015, py1 - 0.015, z, z + 0.04, M["steel_dark"], bevel=0.002)
mv(2, "glas", 0.04, 2.56, py0 + 0.036, py0 + 0.044, 0.74, 2.06, M["glass"], bevel=0)
# 3: tät plywoodvägg med ett liggande fönsterband i ögonhöjd, verktyg kan hänga på verkstadssidan
mv(3, "nedre", 0, 2.6, py0, py1, PZ, 1.2, V["partition"])
mv(3, "ovre", 0, 2.6, py0, py1, 1.6, 2.1, V["partition"])
for xa, xb in ((0, 0.25), (2.35, 2.6)):
    mv(3, "sida", xa, xb, py0, py1, 1.2, 1.6, V["partition"])
for z in (1.2, 1.57):
    mv(3, "karm", 0.25, 2.35, py0 - 0.008, py1 + 0.008, z, z + 0.03, V["oak"])
for x in (0.25, 2.32):
    mv(3, "karm", x, x + 0.03, py0 - 0.008, py1 + 0.008, 1.2, 1.6, V["oak"])
mv(3, "glas", 0.28, 2.32, py0 + 0.036, py0 + 0.044, 1.23, 1.57, M["glass"], bevel=0)
# 4: hyllvägg, skåpdel nedtill och öppna fack mot verkstaden med glas i ryggen
mv(4, "skap", 0, 2.6, py0 - 0.22, py1, PZ, 0.9, V["partition"])
mv(4, "skiva", 0, 2.6, py0 - 0.24, py1, 0.9, 0.93, V["oak"])
for i in range(1, 4):
    x = i * 2.6 / 4
    mv(4, "skapspringa", x - 0.003, x + 0.003, py0 - 0.223, py0 - 0.22, 0.03, 0.88, M["steel_dark"], bevel=0)
for i in range(5):
    x = i * (2.6 - 0.02) / 4
    mv(4, "gavel", x, x + 0.02, py0 - 0.22, py1, 0.93, 2.1, V["birch"], bevel=0.001)
for z in (1.31, 1.69, 2.08):
    mv(4, "hyllplan", 0, 2.6, py0 - 0.22, py1, z, z + 0.02, V["birch"], bevel=0.001)
mv(4, "glas", 0.02, 2.58, py1 - 0.02, py1 - 0.012, 0.93, 2.08, M["glass"], bevel=0)
for (i, j, m, w, h) in [(0, 0, "blue", 0.3, 0.2), (1, 1, "yellow", 0.25, 0.16), (2, 0, "orange", 0.35, 0.22), (3, 2, "ltgrey", 0.3, 0.18), (1, 2, "green", 0.2, 0.2), (3, 0, "ltgrey", 0.4, 0.24)]:
    xa = i * 0.645 + 0.1; za = (0.93, 1.33, 1.71)[j]
    mv(4, "sak", xa, xa + w, py0 - 0.18, py0 - 0.02, za, za + h, M[m], bevel=0.01)
# 5: tät vägg med ett stort fönster i mitten
mv(5, "nedre", 0, 2.6, py0, py1, PZ, 0.9, V["partition"])
mv(5, "ovre", 0, 2.6, py0, py1, 2.0, 2.1, V["partition"])
for xa, xb in ((0, 0.55), (2.05, 2.6)):
    mv(5, "sida", xa, xb, py0, py1, 0.9, 2.0, V["partition"])
for z in (0.9, 1.96):
    mv(5, "karm", 0.55, 2.05, py0 - 0.01, py1 + 0.01, z, z + 0.04, V["oak"])
for x in (0.55, 2.01):
    mv(5, "karm", x, x + 0.04, py0 - 0.01, py1 + 0.01, 0.9, 2.0, V["oak"])
mv(5, "glas", 0.59, 2.01, py0 + 0.036, py0 + 0.044, 0.94, 1.96, M["glass"], bevel=0)
# 6: tät vägg med industriglas bara i mitten (svarta stålprofiler i rutnät), tät dörr
mv(6, "nedre", 0, 2.6, py0, py1, PZ, 0.9, V["partition"])
mv(6, "ovre", 0, 2.6, py0, py1, 2.0, 2.1, V["partition"])
for xa, xb in ((0, 0.5), (2.1, 2.6)):
    mv(6, "sida", xa, xb, py0, py1, 0.9, 2.0, V["partition"])
for i in range(5):
    x = 0.5 + i * (1.6 - 0.04) / 4
    mv(6, "profil", x, x + 0.04, py0 + 0.01, py1 - 0.01, 0.9, 2.0, M["steel_dark"], bevel=0.002)
for z in (0.9, 1.26, 1.61, 1.96):
    mv(6, "sprojs", 0.5, 2.1, py0 + 0.01, py1 - 0.01, z, z + 0.04, M["steel_dark"], bevel=0.002)
mv(6, "glas", 0.54, 2.06, py0 + 0.036, py0 + 0.044, 0.94, 1.96, M["glass"], bevel=0)

for x in (2.6, 3.45):
    bb("Kontorsdorr_karm", x, x + 0.05, py0, py1, PZ, 2.1, V["oak"])

# Dörren till kontoret finns i en utformning per mellanvägg (MD1_ ... MD5_) så att den hör ihop med väggen.
# Gångjärnen sitter mot pilastern; i renderingen står den öppen in mot kontoret om inte --dorr stangd anges.
DOOR_OPEN = arg("--dorr", "oppen") != "stangd"
def door(k, frame, glass_z, solid=None, bars=()):
    """frame: material på ramen. glass_z: (z0, z1) för glaset. solid: material på täta fält, bars: höjder för spröjs."""
    dg = empty(f"Dorrnav{k}", (3.45, py1, PZ), (0, 0, -math.radians(82) if DOOR_OPEN else 0))
    def part(name, *a, **kw):
        return bb(f"MD{k}_{name}", *a, parent=dg, **kw)
    for xa, xb in ((-0.8, -0.72), (-0.08, 0.0)):
        part("stolpe", xa, xb, -0.02, 0.02, 0.01, 2.08, frame)
    for za, zb in ((0.01, 0.2), (2.0, 2.08)):
        part("regel", -0.72, -0.08, -0.02, 0.02, za, zb, frame)
    if glass_z is None:      # helt tät dörr
        part("spegel", -0.72, -0.08, -0.02, 0.02, 0.2, 2.0, frame)
        g0 = g1 = None
    else:
        g0, g1 = glass_z
    fill = solid if solid is not None else frame
    if g0 is not None and g0 > 0.2: part("spegel", -0.72, -0.08, -0.012 if solid is not None else -0.02, 0.012 if solid is not None else 0.02, 0.2, g0, fill)
    if g1 is not None and g1 < 2.0: part("spegel_o", -0.72, -0.08, -0.012 if solid is not None else -0.02, 0.012 if solid is not None else 0.02, g1, 2.0, fill)
    if g0 is not None: part("glas", -0.72, -0.08, -0.004, 0.004, g0, g1, M["glass"], bevel=0)
    for z in bars:
        part("sprojs", -0.72, -0.08, -0.015, 0.015, z, z + 0.03, frame, bevel=0.002)
    for sy in (-0.05, 0.05):
        tube(f"MD{k}_handtag", (-0.74, sy, 1.02), (-0.62, sy, 1.02), 0.009, M["alu"], parent=dg)
    tube(f"MD{k}_handtag", (-0.74, -0.05, 1.02), (-0.74, 0.05, 1.02), 0.007, M["alu"], parent=dg)
door(1, V["oak"], (1.0, 2.0), solid=V["partition"])                      # ek med glas från bröstningens höjd
door(2, M["steel_dark"], (0.7, 2.0), solid=V["partition"], bars=(1.17, 1.63))   # stålram med samma spröjs som väggen
door(3, V["partition"], (1.2, 1.6))                                      # tät dörr, glaset i linje med fönsterbandet
door(4, V["birch"], (0.93, 2.0), solid=V["partition"], bars=(1.31, 1.69))  # björk, spröjs i linje med hyllplanen
door(5, V["partition"], (0.9, 1.96))                                     # tät dörr, glaset i linje med det stora fönstret
door(6, V["partition"], None)                                            # helt tät dörr

MV_SHOW = int(arg("--mellanvagg", 1))
for o in bpy.data.objects:
    if o.name[:2] in ("MV", "MD") and o.name[2].isdigit() and o.name[2] != str(MV_SHOW):
        o.hide_render = True
# bara kontoret isoleras och värms: element på mellanväggens insida
bb("Element", 0.6, 1.6, py1, py1 + 0.07, PZ + 0.15, PZ + 0.65, M["white"], bevel=0.01)
for x in (0.75, 1.45):
    bb("Element_fot", x - 0.02, x + 0.02, py1, py1 + 0.07, PZ, PZ + 0.15, M["white"])
# skrivbord längs bakväggen under fönstret
dz = PZ + 0.74
bb("Skrivbord_skiva", 0.012, W - 0.012, 8.82, L - 0.012, dz - 0.035, dz, V["oak"])   # hela bakväggen
bb("Skrivbord_hurts", 0.55, 0.97, 8.9, L - 0.06, PZ + 0.02, dz - 0.035, M["white"])
for i in range(3):
    bb("Skrivbord_lada", 0.56, 0.96, 8.888, 8.9, PZ + 0.04 + i * 0.22, PZ + 0.245 + i * 0.22, M["white"], bevel=0.006)
bb("Skrivbord_skap", 3.3, W - 0.03, 8.9, L - 0.06, PZ + 0.02, dz - 0.035, M["white"])
bb("Skrivbord_skap_dorr", 3.31, W - 0.04, 8.888, 8.9, PZ + 0.04, dz - 0.05, M["white"], bevel=0.006)
bb("Skrivbord_stod", 1.45, 1.47, 8.9, L - 0.06, PZ, dz - 0.035, M["white"])
# 3D-skrivare till vänster på skivan
bb("Skrivare3D_bas", 0.08, 0.5, 9.05, 9.47, dz, dz + 0.06, V["charcoal"], bevel=0.01)
for y in (9.1, 9.42):
    bb("Skrivare3D_stolpe", 0.27, 0.31, y - 0.02, y + 0.02, dz + 0.06, dz + 0.5, V["charcoal"])
bb("Skrivare3D_bom", 0.27, 0.31, 9.08, 9.44, dz + 0.5, dz + 0.54, V["charcoal"])
bb("Skrivare3D_axel", 0.26, 0.32, 9.1, 9.42, dz + 0.3, dz + 0.33, M["alu"])
bb("Skrivare3D_huvud", 0.22, 0.3, 9.22, 9.3, dz + 0.26, dz + 0.36, M["orange"], bevel=0.01)
bb("Skrivare3D_badd", 0.14, 0.44, 9.12, 9.4, dz + 0.075, dz + 0.085, M["alu"])
cyl("Skrivare3D_utskrift", (0.29, 9.26, dz + 0.135), 0.04, 0.1, M["green"], seg=6)
cyl("Skrivare3D_spole", (0.29, 9.26, dz + 0.6), 0.09, 0.05, M["blue"], rot=(0, math.pi / 2, 0))
# laser till höger på skivan, med utsug rakt ut genom väggen
bb("Laser_lada", 3.08, 3.76, 9.0, 9.5, dz, dz + 0.2, M["ltgrey"], bevel=0.015)
bb("Laser_lock", 3.1, 3.74, 9.02, 9.48, dz + 0.2, dz + 0.24, M["orange"], bevel=0.01)
bb("Laser_panel", 3.62, 3.72, 8.995, 9.0, dz + 0.05, dz + 0.15, V["charcoal"])
duct((3.55, 9.54, dz + 0.1), (3.55, 9.54, 2.0), 0.035)
cyl("Laser_ventil", (3.55, L - 0.01, 2.0), 0.06, 0.02, M["white"], rot=(math.pi / 2, 0, 0))
bb("Dator", 2.75, 2.95, 9.0, L - 0.12, PZ + 0.02, PZ + 0.46, V["charcoal"], bevel=0.01)
# skärm, tangentbord, mus, bärbar dator
bb("Skarm_fot", 1.9, 2.1, 9.28, 9.42, dz, dz + 0.012, V["charcoal"])
tube("Skarm_arm", (2.0, 9.38, dz), (2.0, 9.38, dz + 0.3), 0.015, V["charcoal"])
bb("Skarm_ram", 1.58, 2.42, 9.33, 9.355, dz + 0.12, dz + 0.5, V["charcoal"], bevel=0.004)
bb("Skarm_bild", 1.595, 2.405, 9.326, 9.33, dz + 0.135, dz + 0.485, V["screen"], bevel=0)
bb("Tangentbord", 1.78, 2.22, 9.0, 9.14, dz, dz + 0.015, V["charcoal"], bevel=0.004)
bb("Mus", 2.32, 2.38, 9.02, 9.12, dz, dz + 0.03, V["charcoal"], bevel=0.012)
bb("Laptop", 1.0, 1.32, 9.05, 9.27, dz, dz + 0.015, M["ltgrey"], bevel=0.004)
box("Laptop_lock", (1.16, 9.3, dz + 0.11), (0.32, 0.012, 0.21), M["ltgrey"], rot=(-0.25, 0, 0))
cyl("Kopp", (2.6, 9.1, dz + 0.045), 0.04, 0.09, M["white"])
# kontorsstol
cx_, cy_ = 2.0, 8.4
for k in range(5):
    a = k * math.tau / 5
    tube("Stol_kryss", (cx_, cy_, PZ + 0.08), (cx_ + 0.28 * math.cos(a), cy_ + 0.28 * math.sin(a), PZ + 0.05), 0.014, M["alu"])
    cyl("Stol_hjul", (cx_ + 0.28 * math.cos(a), cy_ + 0.28 * math.sin(a), PZ + 0.025), 0.025, 0.03, M["rubber"], rot=(0, math.pi / 2, a), seg=12)
tube("Stol_pelare", (cx_, cy_, PZ + 0.08), (cx_, cy_, PZ + 0.44), 0.025, M["alu"])
bb("Stol_sits", cx_ - 0.24, cx_ + 0.24, cy_ - 0.23, cy_ + 0.23, PZ + 0.44, PZ + 0.52, V["charcoal"], bevel=0.03)
box("Stol_rygg", (cx_, cy_ - 0.25, PZ + 0.82), (0.44, 0.05, 0.52), V["charcoal"], rot=(0.1, 0, 0), bevel=0.02)
# hyllor, matta, växt, uttag
for z in (1.2, 1.55, 1.9):
    bb("Kontorshylla", 0, 0.24, 7.95, 8.75, z, z + 0.025, V["oak"])
    y = 7.99
    while y < 8.6:
        t = random.uniform(0.025, 0.06); hgt = random.uniform(0.18, 0.27)
        if random.random() < 0.8:
            bb("Bok", 0.03, 0.03 + random.uniform(0.14, 0.19), y, y + t, z + 0.025, z + 0.025 + hgt, random.choice(PAINT + [V["green"], V["oak"]]), bevel=0.002)
        y += t + 0.004
bb("Kontorsmatta", 1.1, 2.9, 7.95, 8.75, PZ, PZ + 0.012, V["rug"], bevel=0.004)
cyl("Kruka", (2.72, 9.42, dz + 0.06), 0.05, 0.12, M["terracotta"], r2=0.065)
for k in range(7):
    a = k * 2.4
    tube("Vaxt_blad", (2.72, 9.42, dz + 0.12), (2.72 + 0.1 * math.cos(a), 9.42 + 0.08 * math.sin(a), dz + 0.3 + 0.04 * (k % 3)), 0.012, V["plant"], seg=8)
for x in (0.7, 1.25, 2.9, 3.3):
    outlet("B", x, dz + 0.18)
outlet("L", 8.2, PZ + 0.3)
