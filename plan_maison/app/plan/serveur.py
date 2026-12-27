"""Pages et API. Trois portes d'entrée :

  - par Home Assistant (« ingress ») : déjà identifié ;
  - en direct sur le port 8099 : mot de passe obligatoire ;
  - /ecran : une liseuse reliée par un code à 6 chiffres ; elle voit la maison et règle les pièces, mais ne modifie pas le plan.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import time
from pathlib import Path

from aiohttp import web

from . import VERSION, config
from .ha import ErreurHA
from .maison import Maison

WEB = Path(__file__).resolve().parent.parent / "web"
INGRESS_IP = "172.30.32.2"               # seule adresse d'où Home Assistant relaie ses pages
TEMOIN, ECRAN = "plan", "ecran"
DUREE_S = 180 * 86400


class Serveur:
    def __init__(self, maison: Maison, mot_de_passe: str = "", module_ha: bool = False):
        self.maison, self.mdp, self.module_ha = maison, mot_de_passe, module_ha
        self._echecs: dict[str, list[float]] = {}
        self.web = web.Application(middlewares=[self._garde], client_max_size=256 * 1024)
        r = self.web.router
        r.add_get("/", self.page)
        r.add_get("/ecran", self.page_ecran)
        r.add_post("/connexion", self.connexion)
        r.add_get("/sante", self.sante)
        r.add_get("/api/maison", self.vue)
        r.add_post("/api/action", self.action)
        r.add_get("/api/config", self.lire_config)
        r.add_put("/api/config", self.ecrire_config)
        r.add_post("/api/proposer", self.proposer)
        r.add_get("/api/ecrans", self.ecrans)
        r.add_post("/api/ecrans", self.approuver)
        r.add_post("/api/ecrans/oublier", self.oublier)
        r.add_get("/api/ecran/maison", self.vue)
        r.add_post("/api/ecran/action", self.action)
        r.add_post("/api/ecran/jumelage", self.jumelage)
        r.add_post("/api/ecran/jumelage/etat", self.jumelage_etat)
        r.add_static("/web/", WEB)

    # ------------------------------------------------------------ accès
    def _signe(self, texte: str) -> str:
        return hmac.new(hashlib.sha256(b"plan:" + self.mdp.encode()).digest(), texte.encode(), "sha256").hexdigest()

    def _temoin_valide(self, req) -> bool:
        fin, _, sig = req.cookies.get(TEMOIN, "").partition(".")
        return bool(self.mdp) and fin.isdigit() and int(fin) > time.time() and hmac.compare_digest(sig, self._signe(fin))

    def _admis(self, req) -> bool:
        return self.maison.source.demo or (self.module_ha and req.remote == INGRESS_IP) or self._temoin_valide(req)

    @web.middleware
    async def _garde(self, req, handler):
        ch = req.path
        libre = ch in ("/", "/ecran", "/connexion", "/sante") or ch.startswith(("/web/", "/api/ecran/jumelage"))
        if not libre and not self._admis(req) and not (ch.startswith("/api/ecran/") and self.maison.ecran_valide(req.cookies.get(ECRAN, ""))):
            return web.json_response({"erreur": "Accès refusé"}, status=401)
        if req.method in ("POST", "PUT") and req.content_type != "application/json":
            return web.json_response({"erreur": "Format refusé"}, status=415)      # bloque aussi les formulaires d'autres sites
        try:
            rep = await handler(req)
        except (config.ErreurConfig, KeyError, TypeError, AttributeError, json.JSONDecodeError) as e:
            return web.json_response({"erreur": str(e) if isinstance(e, config.ErreurConfig) else "Demande illisible"}, status=400)
        except ErreurHA as e:
            return web.json_response({"erreur": str(e)}, status=502)
        rep.headers.update({"X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
                            "Cache-Control": "no-cache" if ch.startswith("/web/") else "no-store"})
        return rep

    def _trop(self, req) -> bool:
        """Dix essais ratés par quart d'heure et par adresse, au plus."""
        t = time.monotonic()
        l = self._echecs[req.remote or "?"] = [x for x in self._echecs.get(req.remote or "?", []) if t - x < 900]
        return len(l) >= 10

    async def page(self, req):
        return web.FileResponse(WEB / ("index.html" if self._admis(req) else "connexion.html"))

    async def page_ecran(self, req):
        return web.FileResponse(WEB / "ecran.html")

    async def connexion(self, req):
        if self._trop(req):
            return web.json_response({"erreur": "Trop d'essais : attendre 15 minutes"}, status=429)
        mdp = str((await req.json()).get("mot_de_passe") or "")
        if not self.mdp:
            return web.json_response({"erreur": "Aucun mot de passe n'est configuré : passer par Home Assistant"}, status=403)
        if not hmac.compare_digest(mdp.encode(), self.mdp.encode()):
            self._echecs.setdefault(req.remote or "?", []).append(time.monotonic())
            return web.json_response({"erreur": "Mot de passe refusé"}, status=403)
        fin = str(int(time.time()) + DUREE_S)
        rep = web.json_response({"ok": True})
        rep.set_cookie(TEMOIN, f"{fin}.{self._signe(fin)}", max_age=DUREE_S, httponly=True, samesite="Strict", secure=req.secure)
        return rep

    async def sante(self, req):
        return web.json_response({"ok": self.maison.erreur is None, "version": VERSION}, status=200 if self.maison.erreur is None else 503)

    # ------------------------------------------------------------ maison
    async def vue(self, req):
        rep = web.json_response(self.maison.vue())
        if req.path.startswith("/api/ecran/") and req.cookies.get(ECRAN):      # les navigateurs limitent la durée : on la renouvelle
            rep.set_cookie(ECRAN, req.cookies[ECRAN], max_age=390 * 86400, httponly=True, samesite="Lax", secure=req.secure)
        return rep

    async def action(self, req):
        dit = await self.maison.agir(await req.json())
        return web.json_response({"dit": dit, "maison": self.maison.vue()})

    async def lire_config(self, req):
        return web.json_response({"config": self.maison.cfg, "erreur": self.maison.erreur_config, "choix": self.maison.choix()})

    async def ecrire_config(self, req):
        self.maison.configurer(await req.json())
        return web.json_response({"config": self.maison.cfg})

    async def proposer(self, req):
        return web.json_response({"config": await self.maison.proposer(), "choix": self.maison.choix()})

    # ------------------------------------------------------------ écrans
    async def ecrans(self, req):
        return web.json_response([{"id": e["id"], "depuis": e["depuis"]} for e in self.maison.ecrans()])

    async def approuver(self, req):
        if self._trop(req):
            return web.json_response({"erreur": "Trop d'essais : attendre 15 minutes"}, status=429)
        try:
            self.maison.approuver((await req.json())["code"])
        except config.ErreurConfig:
            self._echecs.setdefault(req.remote or "?", []).append(time.monotonic())
            raise
        return web.json_response({"ok": True})

    async def oublier(self, req):
        self.maison.oublier(str((await req.json())["id"]))
        return web.json_response({"ok": True})

    async def jumelage(self, req):
        return web.json_response(self.maison.demander())

    async def jumelage_etat(self, req):
        etat, jeton = self.maison.retirer_demande(str((await req.json()).get("demande") or ""))
        rep = web.json_response({"etat": etat})
        if jeton:
            rep.set_cookie(ECRAN, jeton, max_age=390 * 86400, httponly=True, samesite="Lax", secure=req.secure)
        return rep
