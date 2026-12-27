"""Démarrage : `python -m plan`. Réglages par variables d'environnement, ou par les options du module de Home Assistant."""
from __future__ import annotations

import asyncio
import json
import logging
import os
import signal
from pathlib import Path

from aiohttp import web

from . import VERSION
from .maison import Maison
from .serveur import Serveur


async def principal() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s : %(message)s")
    logging.getLogger("aiohttp.access").setLevel(logging.WARNING)
    module = bool(os.environ.get("SUPERVISOR_TOKEN"))
    options = json.loads(Path("/data/options.json").read_text()) if module and Path("/data/options.json").is_file() else {}
    demo = os.environ.get("DEMO", "").lower() in ("1", "oui", "true") or bool(options.get("demo"))
    dossier = Path(os.environ.get("DOSSIER_DONNEES") or ("/config" if module else "donnees"))
    if demo:
        from .demo import MaisonDemo
        source, dossier = MaisonDemo(), dossier / "demo"
    else:
        from .ha import ClientHA
        source = ClientHA("http://supervisor/core" if module else os.environ.get("HA_URL", "http://homeassistant.local:8123"),
                          os.environ.get("SUPERVISOR_TOKEN") or os.environ.get("HA_TOKEN", ""))
    maison = Maison(source, dossier)
    lanceur = web.AppRunner(Serveur(maison, options.get("mot_de_passe") or os.environ.get("MOT_DE_PASSE", ""), module).web)
    await lanceur.setup()
    await web.TCPSite(lanceur, os.environ.get("HOTE", "0.0.0.0"), int(os.environ.get("PORT", "8099"))).start()
    logging.info("Plan de maison %s%s, données dans %s", VERSION, " (démo)" if demo else "", dossier)
    fin = asyncio.Event()
    for s in (signal.SIGTERM, signal.SIGINT):
        try:
            asyncio.get_running_loop().add_signal_handler(s, fin.set)
        except NotImplementedError:                    # Windows
            pass
    tache = asyncio.create_task(maison.boucle())
    try:
        await fin.wait()
    finally:
        tache.cancel()
        await lanceur.cleanup()
        await source.fermer()


if __name__ == "__main__":
    asyncio.run(principal())
