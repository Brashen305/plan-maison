"""Accès à Home Assistant. Lecture libre ; écriture sur une liste blanche :

  - climate.set_temperature, seulement sur les thermostats et thermopompes du plan ;
  - climate.set_hvac_mode, seulement sur les thermopompes du plan (un thermostat ne s'éteint pas d'ici : risque de gel) ;
  - light / switch turn_on et turn_off, seulement sur les lumières du plan.
Tout le reste (serrures, garage, chauffe-eau, alarme…) est refusé ici, quoi que demande une page.
"""
from __future__ import annotations

import asyncio

import aiohttp


MODES = ("off", "heat", "cool", "heat_cool", "auto", "dry", "fan_only")


class ErreurHA(RuntimeError):
    pass


class ClientHA:
    demo = False

    def __init__(self, url: str, jeton: str):
        if not jeton:
            raise ErreurHA("Aucun jeton Home Assistant (HA_TOKEN)")
        self.url, self._jeton = url.rstrip("/"), jeton
        self.permis: dict[str, set[str]] = {"climate": set(), "thermopompes": set(), "lumieres": set()}
        self._s: aiohttp.ClientSession | None = None

    def _session(self) -> aiohttp.ClientSession:
        if self._s is None or self._s.closed:
            self._s = aiohttp.ClientSession(headers={"Authorization": f"Bearer {self._jeton}"}, timeout=aiohttp.ClientTimeout(total=20, connect=5))
        return self._s

    async def _appel(self, methode: str, chemin: str, corps: dict | None = None):
        try:
            async with self._session().request(methode, self.url + chemin, json=corps) as r:
                if r.status in (401, 403):
                    raise ErreurHA("Jeton refusé par Home Assistant : en créer un nouveau")
                if r.status >= 400:
                    raise ErreurHA(f"Home Assistant a refusé la commande ({r.status})")
                return await r.json()
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as e:
            raise ErreurHA(f"Home Assistant injoignable ({e.__class__.__name__})") from e

    async def etats(self) -> dict[str, dict]:
        return {e["entity_id"]: e for e in await self._appel("GET", "/api/states")}

    async def zones(self) -> dict:
        """Étages, zones, appareils et entités enregistrés dans Home Assistant (lecture seule)."""
        ws_url = self.url.replace("http", "ws", 1) + ("/websocket" if self.url.endswith("/core") else "/api/websocket")
        r = {}
        try:
            async with self._session().ws_connect(ws_url, max_msg_size=32 * 1024 * 1024) as ws:
                await ws.receive_json(timeout=10)
                await ws.send_json({"type": "auth", "access_token": self._jeton})
                if (await ws.receive_json(timeout=10)).get("type") != "auth_ok":
                    raise ErreurHA("Jeton refusé par Home Assistant : en créer un nouveau")
                for n, (cle, reg) in enumerate((("etages", "floor"), ("zones", "area"), ("appareils", "device"), ("entites", "entity")), 1):
                    await ws.send_json({"id": n, "type": f"config/{reg}_registry/list"})
                    m = await ws.receive_json(timeout=20)
                    r[cle] = m.get("result") or [] if m.get("success") else []
        except (aiohttp.ClientError, asyncio.TimeoutError, TypeError, ValueError) as e:
            raise ErreurHA(f"Zones de Home Assistant illisibles ({e.__class__.__name__})") from e
        return r

    async def regler(self, thermostat: str, consigne: float) -> None:
        if thermostat not in self.permis["climate"]:
            raise ErreurHA("Commande refusée : ce thermostat n'est pas sur le plan")
        await self._appel("POST", "/api/services/climate/set_temperature", {"entity_id": thermostat, "temperature": consigne})

    async def changer_mode(self, thermopompe: str, mode: str) -> None:
        if thermopompe not in self.permis["thermopompes"] or mode not in MODES:
            raise ErreurHA("Commande refusée : cette thermopompe n'est pas sur le plan, ou ce mode n'existe pas")
        await self._appel("POST", "/api/services/climate/set_hvac_mode", {"entity_id": thermopompe, "hvac_mode": mode})

    async def allumer(self, lumiere: str, allume: bool) -> None:
        if lumiere not in self.permis["lumieres"] or lumiere.split(".")[0] not in ("light", "switch"):
            raise ErreurHA("Commande refusée : cette lumière n'est pas sur le plan")
        await self._appel("POST", f"/api/services/{lumiere.split('.')[0]}/turn_{'on' if allume else 'off'}", {"entity_id": lumiere})

    async def fermer(self) -> None:
        if self._s:
            await self._s.close()
