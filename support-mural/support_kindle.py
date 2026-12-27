"""Station d'accueil murale du Kindle 10e gen. (KT4), à l'endroit, dans son étui officiel en tissu, rabat replié derrière.
UNE SEULE PIÈCE. On pose le Kindle : il se branche sur la fiche micro-USB cachée dans le bas. On le soulève : il se débranche.
La fiche entre par l'arrière ; on la colle (colle chaude) pendant qu'elle est branchée au Kindle en place : elle est alignée.
Usage : python3 support_kindle.py   (pip install cadquery)  ->  station.stl, gabarit.stl, station.step
Repère : x à droite, y vers le haut, z vers toi ; origine au coin bas gauche de l'étui ; le dos du logement est à z = 0.
S'impriment debout, sans support d'impression, dans l'orientation des STL."""
import cadquery as cq

# --- étui avec le Kindle, rabat replié derrière (mesuré au ruban, ± 1 mm) ---
LARGEUR, HAUTEUR, EPAISSEUR = 115.5, 162.0, 14.2     # lu : 114,6 à 115,4 ; 162 ; 13,7 à 14,4
RELIURE, RELIURE_BAS = 4.8, 14.0           # la reliure dépasse à gauche, à partir de cette hauteur
PRISE_X = LARGEUR / 2 - 12.5               # prise : 12,5 mm à gauche du centre
PRISE_Z = 10.0                             # centre de la prise, depuis le dos de l'étui
# --- fiche micro-USB (à mesurer sur la sienne) ---
FICHE_L, FICHE_E, FICHE_H = 11.5, 7.0, 17.6     # largeur, épaisseur (estimée), hauteur du corps
COLLET_L, COLLET_H, CABLE = 6.6, 4.8, 3.9
# --- réglages ---
JEU_COIN, JEU, JEU_Z = 0.7, 1.2, 1.2       # imprimé sans gabarit : plutôt trop grand ; coins du bas calés au ruban, épaisseur reprise par les languettes
PAROI, FACE, LEVRE, DOS = 2.8, 3.2, 6.0, 4.6
SOCLE = 25.0                               # hauteur du bas, sous l'étui
COIN = 16.0                                # l'étui repose sur ses deux coins ; creux entre les deux : le bouton reste libre
JEU_FICHE = 2.0                            # vide autour de la fiche, rempli de colle
H_COTES, H_DOS = 100.0, 132.0
BOSSE = 3.0                                # avancée des languettes : tiennent un étui de 12,7 (fiche du fabricant) à 15 mm

ZF = EPAISSEUR + JEU_Z                     # dessous des lèvres : le Kindle y est poussé par les languettes
AV = ZF + FACE
XG, XD = -JEU - RELIURE, LARGEUR + JEU
E0, E1 = XG - PAROI, XD + PAROI
PZ = PRISE_Z + JEU_Z                       # position de la prise quand l'étui touche les lèvres
X0, X1 = COIN, LARGEUR - COIN              # ouverture du socle


def boite(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def profil(points_yz, x0, x1):
    return cq.Workplane("YZ").polyline(points_yz).close().extrude(x1 - x0).translate((x0, 0, 0))


def cyl_y(x, z, r, y0, y1):
    return cq.Workplane("XZ").circle(r).extrude(-(y1 - y0)).translate((x, y0, z))


def station():
    s = boite(E0, E1, -SOCLE, H_DOS, -DOS, 0)                                       # dos
    s = s.union(boite(E0, E1, -SOCLE, 0, -DOS, AV))                                  # bas
    s = s.union(boite(E0, E1, -1, 5, ZF, AV))                                        # lèvre du bas
    s = s.cut(boite(X0, X1, -5, 1, 0, ZF))                                           # creux sous le Kindle (bouton)
    s = s.union(boite(E0, XG, -1, H_COTES, -DOS, AV)).union(boite(XD, E1, -1, H_COTES, -DOS, AV))  # côtés
    s = s.union(boite(E0, LEVRE, -1, H_COTES, ZF, AV)).union(boite(LARGEUR - LEVRE, E1, -1, H_COTES, ZF, AV))   # lèvres
    # cales des coins : elles centrent l'étui juste avant que la fiche entre
    c = RELIURE_BAS - 2.5
    s = s.union(profil([(-1, -1), (c, -1), (c, 0), (c - 3, ZF), (-1, ZF)], XG - .5, -JEU_COIN))
    s = s.union(boite(LARGEUR + JEU_COIN, XD + .5, -1, c, -1, ZF))
    for x, sens in ((-JEU_COIN, -1), (LARGEUR + JEU_COIN, 1)):
        coin = cq.Workplane("XY").polyline([(x, c - 2.2), (x, c + 1), (x + sens * 1.6, c + 1)]).close().extrude(ZF + 2).translate((0, 0, -.01))
        s = s.cut(coin.intersect(boite(-10, LARGEUR + 10, 0, 30, 0, ZF)))
    # haut des côtés en biseau
    s = s.cut(profil([(H_COTES + 1, .01), (H_COTES + 1, AV + 1), (H_COTES - 12, AV + 1), (H_COTES, 3)], E0 - 1, LEVRE + 1))
    s = s.cut(profil([(H_COTES + 1, .01), (H_COTES + 1, AV + 1), (H_COTES - 12, AV + 1), (H_COTES, 3)], LARGEUR - LEVRE - 1, E1 + 1))
    # languettes : poussent l'étui vers l'avant, donc la prise est toujours au même endroit
    for x in (29, LARGEUR - 29):
        l, y0, y1 = 15, 18, 74
        trou = cq.Workplane("XY").polyline([(x - l / 2 - 1.6, y0), (x + l / 2 + 1.6, y0), (x + l / 2 + 1.6, y1), (x, y1 + l / 2 + 1.6), (x - l / 2 - 1.6, y1)]).close().extrude(DOS + 2).translate((0, 0, -DOS - 1))
        s = s.cut(trou)
        lame = profil([(y0 - 1, -2.2), (y0 - 1, 0), (y1 - 14, 0), (y1 - 10, BOSSE), (y1 - 7, BOSSE), (y1 - 1.6, -1.2), (y1 - 1.6, -2.2)], x - l / 2, x + l / 2)
        s = s.union(lame)
    s = s.cut(cq.Workplane("XY").polyline([(LARGEUR / 2 - 13, 26), (LARGEUR / 2 + 13, 26), (LARGEUR / 2 + 13, 92), (LARGEUR / 2, 105), (LARGEUR / 2 - 13, 92)]).close().extrude(DOS + 2).translate((0, 0, -DOS - 1)))
    # vis au mur n° 8, tête fraisée noyée
    for x, y in ((22, 112), (LARGEUR - 22, 112), (LARGEUR / 2, 14)):
        s = s.cut(cq.Workplane("XY").circle(2.3).extrude(DOS + 2).translate((x, y, -DOS - 1)))
        s = s.cut(cq.Workplane("XY").circle(2.3).workplane(offset=3.0).circle(4.9).loft().translate((x, y, -2.99)))
    # logement de la fiche : ouvert derrière et dessous ; rainures pour que la colle s'accroche
    l = FICHE_L / 2 + JEU_FICHE
    s = s.cut(boite(PRISE_X - l, PRISE_X + l, -SOCLE - 1, 1, -DOS - 1, PZ + FICHE_E / 2 + JEU_FICHE - .4))
    for y in (-16, -10):
        for x in (PRISE_X - l - 1.5, PRISE_X + l - .01):
            s = s.cut(boite(x, x + 1.51, y, y + 2, 0, PZ + 2))
    # arêtes verticales adoucies devant
    for x in (E0, E1):
        s = s.edges(cq.selectors.BoxSelector((x - .1, -SOCLE - 1, AV - .1), (x + .1, H_COTES, AV + .1))).edges("|Y").fillet(2.4)
    return s


ZC = PZ - FICHE_E / 2


def etui(largeur=LARGEUR, epaisseur=EPAISSEUR, reliure=RELIURE):
    d = (LARGEUR - largeur) / 2
    e = boite(d, d + largeur, 0, HAUTEUR, ZF - epaisseur, ZF).edges("|Z").fillet(6)
    return e.union(boite(d - reliure, d + 3, RELIURE_BAS, HAUTEUR - RELIURE_BAS, ZF - epaisseur, ZF - 2))


def fiche():
    f = boite(PRISE_X - FICHE_L / 2, PRISE_X + FICHE_L / 2, .5 - FICHE_H, .5, ZC, ZC + FICHE_E)
    f = f.union(boite(PRISE_X - 3.42, PRISE_X + 3.42, .4, 6, PZ - .9, PZ + .9))
    f = f.union(cyl_y(PRISE_X, PZ, COLLET_L / 2, .5 - FICHE_H - COLLET_H, .6 - FICHE_H))
    return f.union(cyl_y(PRISE_X, PZ, CABLE / 2, -90, -20))


if __name__ == "__main__":
    S = station()
    G = S.intersect(boite(-50, 200, -4, 17, -50, 50))
    vol = lambda a, b: sum(x.Volume() for x in a.intersect(b).solids().vals())
    for n, p in (("station", S), ("gabarit", G)):
        b = p.val().BoundingBox()
        print(f"{n:8s} {b.xlen:6.1f} x {b.ylen:6.1f} x {b.zlen:5.1f} mm  {sum(x.Volume() for x in p.solids().vals())/1000:5.0f} cm3  valide={p.val().isValid()} solides={p.solids().size()}")
        d = p.rotate((0, 0, 0), (1, 0, 0), 90)
        b = d.val().BoundingBox()
        cq.exporters.export(d.translate((-b.xmin, -b.ymin, -b.zmin)), n + ".stl", tolerance=.05, angularTolerance=.15)
    print("étui / station (languettes au repos), levé de 0, 3, 20, 60, 120 mm :", [round(vol(S, etui().translate((0, d, 0)))) for d in (0, 3, 20, 60, 120)])
    print("étuis de 114, 115,5, 116,5 mm × 12,7, 14,2, 15 mm, posés, mm3 qui se touchent :", [round(vol(S, etui(l, e))) for l in (114, 115.5, 116.5) for e in (12.7, 14.2, 15.0)])
    print("fiche / station, décalée de ± 1 mm :", [round(vol(S, fiche().translate((x, 0, z))), 2) for x in (-1, 0, 1) for z in (-1, 0, 1)])
    cq.exporters.export(S, "station.step")
