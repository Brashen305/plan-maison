import asyncio
import json
import re
import sys
from pathlib import Path

import pytest
import yaml
from aiohttp.test_utils import TestClient, TestServer

RACINE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RACINE / "plan_maison" / "app"), str(RACINE / "idees" / "extraits")]

import aveugle  # noqa: E402
import deneigement  # noqa: E402
import energie  # noqa: E402
import saison  # noqa: E402
from plan import VERSION, config  # noqa: E402
from plan.demo import MaisonDemo  # noqa: E402
from plan.ha import ClientHA, ErreurHA  # noqa: E402
from plan.maison import Maison  # noqa: E402
from plan.serveur import ECRAN, Serveur  # noqa: E402


@pytest.fixture
def maison(tmp_path):
    m = Maison(MaisonDemo(), tmp_path)
    asyncio.run(m.relire())
    return m


def piece(m, i):
    return next(p for e in m.vue()["etages"] for p in e["pieces"] if p["id"] == i)


def avec_client(m, f, **k):
    async def essai():
        async with TestClient(TestServer(Serveur(m, **k).web)) as c:
            return await f(c)
    return asyncio.run(essai())


# ---------------------------------------------------------------- configuration
def test_exemple_et_aller_retour(tmp_path):
    cfg = config.verifier(yaml.safe_load((RACINE / "exemples" / "maison.exemple.yaml").read_text(encoding="utf-8")))
    assert [e["nom"] for e in cfg["etages"]] == ["Sous-sol", "Rez-de-chaussée"]
    f = tmp_path / "maison.yaml"
    config.ecrire(f, cfg)
    assert config.lire(f) == cfg
    config.ecrire(f, {**cfg, "nom": "Autre"})
    assert "Notre maison" in f.with_name("maison.yaml.avant").read_text(encoding="utf-8")


@pytest.mark.parametrize("champ,valeur", [("climate", "lock.entree"), ("lumieres", ["lock.entree"]), ("lumieres", ["climate.x"]), ("temperature", "x"),
                                          ("l", 0), ("x", "gauche"), ("points", [[0, 0], [1, 1]]), ("nom", "")])
def test_erreurs_expliquees(champ, valeur):
    p = {"nom": "Salon", "x": 0, "y": 0, "l": 10, "h": 10, champ: valeur}
    with pytest.raises(config.ErreurConfig):
        config.verifier({"etages": [{"nom": "RDC", "pieces": [p]}]})


def test_noms_en_double_ont_des_identifiants_differents():
    p = {"nom": "Chambre", "x": 0, "y": 0, "l": 10, "h": 10}
    ids = [x["id"] for e in config.verifier({"etages": [{"nom": "A", "pieces": [p, p]}, {"nom": "A", "pieces": [p]}]})["etages"] for x in e["pieces"]]
    assert len(set(ids)) == 3


def test_proposition_depuis_home_assistant(maison):
    cfg = asyncio.run(maison.proposer())
    assert [e["nom"] for e in cfg["etages"]] == ["Sous-sol", "Rez-de-chaussée", "Étage"]
    salon = next(p for p in cfg["etages"][1]["pieces"] if p["nom"] == "Salon")
    assert salon["climate"] == "climate.salon" and salon["thermopompe"] == "climate.thermopompe" and salon["temperature"] == "sensor.salon_temperature" and salon["lumieres"] == ["light.salon"]


def test_proposition_sans_aucune_zone():
    assert config.proposer({}, {})["etages"][0]["pieces"] == []


# ---------------------------------------------------------------- maison
def test_vue_et_commandes(maison):
    s = piece(maison, "salon")
    assert s["thermostat"]["reglable"] and s["temp"] == pytest.approx(20.6, abs=.5) and s["mouvement"]
    assert piece(maison, "entree")["ouvert"] and not piece(maison, "garage")["ouvert"]
    asyncio.run(maison.agir({"piece": "salon", "action": "consigne", "valeur": 21.3}))
    assert piece(maison, "salon")["thermostat"]["consigne"] == 21.5
    asyncio.run(maison.agir({"piece": "salon", "action": "consigne", "valeur": 99}))
    assert piece(maison, "salon")["thermostat"]["consigne"] == 25
    asyncio.run(maison.agir({"piece": "salon", "action": "lumiere", "valeur": False}))
    assert piece(maison, "salon")["lumieres"][0]["allume"] is False


def test_thermopompe_a_cote_d_une_plinthe(maison):
    s = piece(maison, "salon")
    assert s["activite"] == "chauffe" and s["vise"] == 21 and s["thermostat"]["consigne"] == 19 and "cool" in s["thermopompe"]["modes"]
    agir = lambda **d: asyncio.run(maison.agir({"piece": "salon", **d}))
    agir(action="consigne", appareil="thermopompe", valeur=21.5)
    s = piece(maison, "salon")
    assert s["thermopompe"]["consigne"] == 21.5 and s["thermostat"]["consigne"] == 19          # la plinthe n'a pas bougé
    agir(action="mode", valeur="cool")
    agir(action="consigne", appareil="thermopompe", valeur=10)
    s = piece(maison, "salon")
    assert s["thermopompe"]["consigne"] == 18 and s["activite"] == "climatise" and s["vise"] == 18
    agir(action="mode", valeur="off")
    s = piece(maison, "salon")
    assert not s["thermopompe"]["reglable"] and s["thermopompe"]["modes"] and s["activite"] is None and s["vise"] == 19
    with pytest.raises(config.ErreurConfig):
        agir(action="consigne", appareil="thermopompe", valeur=21)


def test_thermopompe_seule_dans_une_piece(maison):
    cfg = json.loads(json.dumps(maison.cfg))
    del next(p for e in cfg["etages"] for p in e["pieces"] if p["id"] == "salon")["climate"]
    maison.configurer(cfg)
    asyncio.run(maison.agir({"piece": "salon", "action": "consigne", "valeur": 20}))
    assert piece(maison, "salon")["thermopompe"]["consigne"] == 20 and "climate.salon" not in maison.source.permis["climate"]


@pytest.mark.parametrize("d", [{"piece": "garage", "action": "consigne", "valeur": 20}, {"piece": "garage", "action": "lumiere", "valeur": True},
                               {"piece": "salon", "action": "lumiere", "lumiere": "lock.entree", "valeur": True}, {"piece": "x", "action": "consigne", "valeur": 20},
                               {"piece": "salon", "action": "ouvrir", "valeur": 1}, {"piece": "cuisine", "action": "mode", "valeur": "off"},
                               {"piece": "salon", "action": "mode", "valeur": "heat_cool"}, {"piece": "salon", "action": "consigne", "appareil": "lock.entree", "valeur": 20}, {"piece": "salon", "action": "consigne", "valeur": "nan"}])
def test_commandes_refusees(maison, d):
    with pytest.raises(config.ErreurConfig):
        asyncio.run(maison.agir(d))


def test_lecture_seule(maison):
    maison.configurer({**maison.cfg, "commandes": False})
    s = piece(maison, "salon")
    assert not s["thermostat"]["reglable"] and not s["thermopompe"]["reglable"] and s["thermopompe"]["modes"] == []
    with pytest.raises(config.ErreurConfig):
        asyncio.run(maison.agir({"piece": "salon", "action": "consigne", "valeur": 20}))


def test_liste_blanche_du_client():
    c = ClientHA("http://exemple", "jeton")
    c.permis = {"climate": {"climate.salon"}, "thermopompes": set(), "lumieres": {"light.salon"}}
    for f in (c.regler("climate.autre", 20), c.changer_mode("climate.salon", "off"), c.allumer("light.autre", True), c.allumer("lock.entree", False)):
        with pytest.raises(ErreurHA):
            asyncio.run(f)


def test_fichier_illisible_ne_fait_pas_tomber(tmp_path):
    (tmp_path / "maison.yaml").write_text("etages: [", encoding="utf-8")
    m = Maison(MaisonDemo(), tmp_path)
    v = m.vue()
    assert v["configuree"] is False and "maison.yaml" in v["erreur_config"]


def test_capteur_indisponible(maison):
    maison.etats["sensor.salon_temperature"]["state"] = "unavailable"
    assert piece(maison, "salon")["temp"] is not None          # celle du thermostat
    maison.etats["climate.salon"]["state"] = "unavailable"
    s = piece(maison, "salon")
    assert s["temp"] == pytest.approx(21.8, abs=.5) and not s["thermostat"]["reglable"]     # celle de la thermopompe
    maison.etats["climate.thermopompe"]["state"] = "unavailable"
    s = piece(maison, "salon")
    assert s["temp"] is None and not s["thermopompe"]["reglable"] and s["thermopompe"]["modes"] == [] and s["vise"] is None


# ---------------------------------------------------------------- accès
def test_portes_fermees_hors_demo(maison):
    maison.source.demo = False

    async def f(c):
        assert (await c.get("/api/maison")).status == 401 and (await c.put("/api/config", json={})).status == 401
        assert (await c.get("/api/ecran/maison")).status == 401
        assert (await c.post("/connexion", json={"mot_de_passe": "non"})).status == 403
        assert (await c.post("/connexion", json={"mot_de_passe": "bon"})).status == 200
        assert (await c.get("/api/maison")).status == 200
        assert (await c.post("/api/action", data="x")).status == 415
    avec_client(maison, f, mot_de_passe="bon")


def test_ecran_relie_par_code_et_limite(maison):
    maison.source.demo = False

    async def f(c):
        r = await (await c.post("/api/ecran/jumelage", json={})).json()
        assert (await (await c.post("/api/ecran/jumelage/etat", json={"demande": r["demande"]})).json())["etat"] == "attente"
        assert (await c.post("/api/ecrans", json={"code": r["code"]})).status == 401          # la liseuse ne s'approuve pas elle-même
        maison.approuver(r["code"])
        rep = await c.post("/api/ecran/jumelage/etat", json={"demande": r["demande"]})
        assert (await rep.json())["etat"] == "ok" and rep.cookies[ECRAN]["httponly"]
        assert (await c.get("/api/ecran/maison")).status == 200
        assert (await c.post("/api/ecran/action", json={"piece": "salon", "action": "consigne", "valeur": 20})).status == 200
        assert (await c.get("/api/config")).status == 401 and (await c.put("/api/config", json={})).status == 401 and (await c.get("/api/maison")).status == 401
        maison.oublier(maison.ecrans()[0]["id"])
        assert (await c.get("/api/ecran/maison")).status == 401
    avec_client(maison, f, mot_de_passe="bon")
    assert "cle" not in json.dumps(maison.vue())


def test_codes_devines_bloques(maison):
    async def f(c):
        l = [(await c.post("/api/ecrans", json={"code": f"{i:06d}"})).status for i in range(12)]
        assert l[-1] == 429
    avec_client(maison, f)


# ---------------------------------------------------------------- dépôt
def test_versions_et_pages():
    assert yaml.safe_load((RACINE / "plan_maison" / "config.yaml").read_text(encoding="utf-8"))["version"] == VERSION
    web = RACINE / "plan_maison" / "app" / "web"
    ecran = (web / "ecran.js").read_text(encoding="utf-8")
    assert not re.search(r"=>|\blet\b|\bconst\b|`", ecran)                                   # vieux navigateur
    for f in ("index.html", "connexion.html", "ecran.html", "app.js", "vue3d.js", "ecran.js"):
        assert not re.search(r"""["'(]/(api|web)/""", (web / f).read_text(encoding="utf-8")), f   # adresses relatives (Home Assistant)


def test_vue3d_affichage_seulement_et_murs(tmp_path):
    """La 3D ne lit et n'envoie rien ; un mur partagé est intérieur, un côté libre est extérieur, même pour une pièce en L."""
    import shutil
    import subprocess
    web = RACINE / "plan_maison" / "app" / "web"
    js, page = (web / "vue3d.js").read_text(encoding="utf-8"), (web / "index.html").read_text(encoding="utf-8")
    assert not re.search(r"fetch|api\(|XMLHttp|WebSocket", js) and page.index("vue3d.js") < page.index("app.js")
    if not shutil.which("node"):
        pytest.skip("node absent")
    essai = js + """
      const coins = (p) => p.points || [[p.x, p.y], [p.x + p.l, p.y], [p.x + p.l, p.y + p.h], [p.x, p.y + p.h]];
      const L = {points: [[0, 0], [20, 0], [20, 12], [12, 12], [12, 18], [0, 18]]}, E = {x: 12, y: 12, l: 8, h: 6};
      const somme = (p, o, f) => Vue3D.cotes(p, o).filter(f).reduce((s, c) => s + Math.hypot(c.b[0] - c.a[0], c.b[1] - c.a[1]), 0);
      console.log(JSON.stringify([somme(L, [E], (c) => c.dehors), somme(L, [E], (c) => !c.dehors), somme(E, [L], (c) => c.dehors), somme(E, [], (c) => c.fond)]));"""
    f = tmp_path / "essai.js"
    f.write_text(essai, encoding="utf-8")
    r = json.loads(subprocess.run(["node", str(f)], capture_output=True, text=True, check=True).stdout)
    assert r == pytest.approx([62, 14, 14, 14])


def test_liens_internes():
    for f in RACINE.rglob("*.md"):
        for l in re.findall(r"\]\(([^)#]+)[^)]*\)", f.read_text(encoding="utf-8")):
            assert l.startswith("http") or (f.parent / l).exists(), (f.name, l)


# ---------------------------------------------------------------- extraits
def test_saison():
    s = saison.Saison()
    assert s.decider([13], [13]) == "chauffage" and s.decider([14], [14]) == "entre_saison" and s.decalage() == -1.5
    assert s.decider([13], [12]) == "entre_saison" and s.decider([21], [21]) == "climatisation"
    s.dernier_chaud = 0
    assert not s.permis("cool", 11 * 3600) and s.permis("cool", 12 * 3600) and not s.permis("heat", 1e9)


def test_energie():
    t = {i * 300: {"compteur": 2000.0, "plinthe": 500.0, "eau": 0.0} for i in range(13)}
    t[1500]["compteur"], t[3000]["eau"] = 4000.0, 3000.0
    assert energie.kwh(t, "plinthe") == pytest.approx(.5)
    r = energie.estimer_reste(t, "compteur", ["plinthe"], 300, "eau")
    assert len(r) == 12 and all(w == 1200 for _, w in r)
    tarif = {"abonnement": .5, "tranche1": .05, "seuil": 40, "tranche2": .1, "pointe": .5}
    assert energie.cout(52, 2, tarif) == pytest.approx(.5 + 2 + 1 + 1)
    base, pente = energie.reference([(x, 10 + 1.2 * max(0, 18 - x)) for x in range(-15, 15)])
    assert (base, pente) == (pytest.approx(10), pytest.approx(1.2)) and energie.ecart([(0, .8 * (10 + 21.6))], base, pente) == -20


def test_deneigement():
    f = lambda s: {"attributes": {"STATION_NO": "1", "STATUT": s}}
    assert [x["statut"] for x in deneigement.actifs({"features": [f("Éteint"), f("Allumé"), f("Hors service"), f("Programmé"), f(None)]})] == ["Allumé", "Programmé"]


def test_note_a_l_aveugle():
    t = [20 + (i % 288) / 288 for i in range(288 * 3)]
    assert aveugle.noter(t, lambda i, n: t[i + n]) == (0, pytest.approx(aveugle.noter(t, lambda i, n: t[i])[1]))
    with pytest.raises(ValueError):
        aveugle.noter(t[:10], lambda i, n: 0)
