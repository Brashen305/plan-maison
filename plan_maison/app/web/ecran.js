/* Écran de liseuse : JavaScript ES5 seulement (navigateur ancien). */
(function () {
  "use strict";
  var maison = null, etage = null, piece = null, visee = null, touche = false, occupe = false, demande = null, decalage = 0, dernierBon = 0, minuterieMsg = null, dessine = "", quoi = null;

  function $(id) { return document.getElementById(id); }
  function texte(id, t) { var e = $(id); t = String(t); if (e.textContent !== t) { e.textContent = t; } }
  function deg(v) { return v === null || v === undefined ? "–" : v.toFixed(1).replace(".", ",").replace("-", "−") + "°"; }
  function hm(m) { return Math.floor(m / 60) + " h " + (m % 60 < 10 ? "0" : "") + (m % 60); }
  function sur(t) { return String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;"); }
  function requete(methode, url, corps, suite) {
    var x = new XMLHttpRequest(), fini = false;
    function fin(code, r) { if (!fini) { fini = true; suite(code, r); } }
    x.open(methode, url, true);
    x.timeout = 20000;
    x.onreadystatechange = function () {
      var r = null;
      if (x.readyState !== 4) { return; }
      try { r = JSON.parse(x.responseText); } catch (e) { r = null; }
      fin(x.status, r);
    };
    x.ontimeout = function () { fin(0, null); };
    if (corps) { x.setRequestHeader("Content-Type", "application/json"); }
    x.send(corps ? JSON.stringify(corps) : null);
  }

  /* ---------- dessins de la météo : formes simples, lisibles en petit et en gris (repère 48 × 48) ---------- */
  var TRAIT = ' stroke="#111" stroke-linecap="round" stroke-linejoin="round" ';
  function nuage(dx, dy, e) {
    return '<path transform="translate(' + dx + " " + dy + ") scale(" + e + ')" d="M12 32a8.5 8.5 0 0 1-.6-17A12 12 0 0 1 34.6 14.2 9 9 0 0 1 35 32z" fill="#ddd"' + TRAIT + 'stroke-width="' + (2.6 / e) + '"/>';
  }
  function soleil(x, y, r, l) {
    var s = '<circle cx="' + x + '" cy="' + y + '" r="' + r + '" fill="#111"/>', i, a;
    for (i = 0; i < 8; i++) {
      a = i * Math.PI / 4;
      s += '<path d="M' + (x + Math.cos(a) * (r + 3.5)) + " " + (y + Math.sin(a) * (r + 3.5)) + "L" + (x + Math.cos(a) * (r + 3.5 + l)) + " " + (y + Math.sin(a) * (r + 3.5 + l)) + '"' + TRAIT + 'stroke-width="3"/>';
    }
    return s;
  }
  function lune(dx, dy, e) { return '<path transform="translate(' + dx + " " + dy + ") scale(" + e + ')" d="M30 6A19 19 0 1 0 42 31 15.500 15.500 0 0 1 30 6z" fill="#111"/>'; }
  function goutte(x, y) { return '<path d="M' + x + " " + y + "c-2.200 3.600-3.700 5.600-3.700 7.600a3.700 3.700 0 0 0 7.400 0c0-2-1.500-4-3.700-7.600z\" fill=\"#111\"/>"; }
  function flocon(x, y) {
    var s = "", i, a;
    for (i = 0; i < 3; i++) { a = i * Math.PI / 3 + Math.PI / 6; s += "M" + (x - Math.cos(a) * 5) + " " + (y - Math.sin(a) * 5) + "L" + (x + Math.cos(a) * 5) + " " + (y + Math.sin(a) * 5); }
    return '<path d="' + s + '" fill="none"' + TRAIT + 'stroke-width="2.2"/>';
  }
  function lignes(d) { return '<path d="' + d + '" fill="none"' + TRAIT + 'stroke-width="3.4"/>'; }
  var DESSINS = {
    soleil: soleil(24, 24, 9.5, 5.5), lune: lune(0, 0, 1),
    nuage: nuage(0.5, 3, 1), eclaircies: soleil(31, 16, 7.5, 4) + nuage(0, 13, 0.92), "eclaircies-nuit": lune(18, -1, 0.66) + nuage(0, 13, 0.92),
    pluie: nuage(0.5, -1, 1) + goutte(17, 34) + goutte(31, 34), averse: nuage(0.5, -1, 1) + goutte(12, 34) + goutte(24, 34) + goutte(36, 34),
    neige: nuage(0.5, -2, 1) + flocon(15, 40.5) + flocon(33, 40.5), melange: nuage(0.5, -2, 1) + goutte(15, 34) + flocon(33, 40.5),
    orage: nuage(0.5, -2, 1) + '<path d="M26 25l-9 12h6l-3 10 11-13h-6.500l4.500-9z" fill="#111" stroke="#fff" stroke-width="1.6"/>',
    grele: nuage(0.5, -2, 1) + '<circle cx="13" cy="39" r="3.600" fill="#111"/><circle cx="24" cy="43" r="3.600" fill="#111"/><circle cx="35" cy="39" r="3.600" fill="#111"/>',
    brouillard: lignes("M8 12h32M4 21h32M12 30h32M8 39h26"), vent: lignes("M5 18h24a5.500 5.500 0 1 0-5.500-5.500M5 26h33a5.500 5.500 0 1 1-5.500 5.500M5 34h17a5 5 0 1 1-5 5")
  };
  function dessin(nom, t) { return DESSINS[nom] ? '<svg width="' + t + '" height="' + t + '" viewBox="0 0 48 48">' + DESSINS[nom] + "</svg>" : ""; }
  function poser(e, nom, t) { if (e.getAttribute("data-i") !== nom) { e.setAttribute("data-i", nom); e.innerHTML = dessin(nom, t); } }

  /* ---------- plan ---------- */
  function coins(p) { return p.points || [[p.x, p.y], [p.x + p.l, p.y], [p.x + p.l, p.y + p.h], [p.x, p.y + p.h]]; }
  function centre(p) {      // milieu de la plus large bande : le texte d'une pièce en L reste dans la pièce
    var c = p.points, i, k, a, b, y, xs, haut = 1e9, bas = -1e9, m = null, l, d;
    if (!c) { return { x: p.x + p.l / 2, y: p.y + p.h / 2, l: p.l, h: p.h }; }
    for (i = 0; i < c.length; i++) { haut = Math.min(haut, c[i][1]); bas = Math.max(bas, c[i][1]); }
    for (k = 1; k < 12; k++) {
      y = haut + (bas - haut) * k / 12; xs = [];
      for (i = 0; i < c.length; i++) { a = c[i]; b = c[(i + 1) % c.length]; if ((a[1] > y) !== (b[1] > y)) { xs.push(a[0] + (y - a[1]) / (b[1] - a[1]) * (b[0] - a[0])); } }
      xs.sort(function (u, v) { return u - v; });
      for (i = 0; i + 1 < xs.length; i += 2) {
        l = xs[i + 1] - xs[i]; d = Math.abs(k - 6);
        if (!m || l > m.l + 0.01 || (l > m.l - 0.01 && d < m.d)) { m = { x: (xs[i] + xs[i + 1]) / 2, y: y, l: l, d: d, h: (bas - haut) * 0.6 }; }
      }
    }
    return m || { x: c[0][0], y: c[0][1], l: 5, h: 5 };
  }
  function lEtage() { var i; for (i = 0; i < maison.etages.length; i++) { if (maison.etages[i].id === etage) { return maison.etages[i]; } } return null; }
  function laPiece() { var e = lEtage(), i; for (i = 0; e && i < e.pieces.length; i++) { if (e.pieces[i].id === piece) { return e.pieces[i]; } } return null; }
  function allumee(p) { var i, l = p.lumieres || []; for (i = 0; i < l.length; i++) { if (l[i].allume) { return true; } } return false; }
  function txt(x, y, t, gras, s) { return '<text x="' + x.toFixed(1) + '" y="' + y.toFixed(1) + '" text-anchor="middle" font-size="' + t.toFixed(1) + '"' + (gras ? ' font-weight="700"' : "") + ' fill="#111">' + sur(s) + "</text>"; }

  function hauteur() { return Math.max(640, Math.min(window.innerHeight || 700, 1000)); }
  function dessiner() {
    var e = lEtage(), H = hauteur(), haut = maison.etages.length > 1 ? 122 : 72, h = H - haut - 182 - 30 - 10, s = "", i, j, c, q, p, k, x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, dx, dy, pts, nom, gros, sous, gs, ps;
    $("page").style.height = H + "px"; $("plan").style.top = haut + "px"; $("plan").style.height = h + "px";
    $("panneau").style.top = (H - 182 - 30) + "px"; $("pied").style.top = (H - 28) + "px"; $("etages").style.display = maison.etages.length > 1 ? "block" : "none";
    ps = e.pieces.slice().sort(function (a, b) { return (b.hors ? 1 : 0) - (a.hors ? 1 : 0) || (a.id === piece ? 1 : 0) - (b.id === piece ? 1 : 0); });
    for (i = 0; i < ps.length; i++) { c = coins(ps[i]); for (j = 0; j < c.length; j++) { x0 = Math.min(x0, c[j][0]); x1 = Math.max(x1, c[j][0]); y0 = Math.min(y0, c[j][1]); y1 = Math.max(y1, c[j][1]); } }
    if (!ps.length) { $("plan").innerHTML = ""; dessine = ""; return; }
    k = Math.min(560 / (x1 - x0), (h - 8) / (y1 - y0)); dx = (568 - (x1 - x0) * k) / 2 - x0 * k; dy = (h - (y1 - y0) * k) / 2 - y0 * k;
    for (i = 0; i < ps.length; i++) {
      p = ps[i]; c = coins(p); pts = ""; q = centre(p);
      for (j = 0; j < c.length; j++) { pts += Math.round(c[j][0] * k + dx) + "," + Math.round(c[j][1] * k + dy) + " "; }
      nom = Math.min(17, Math.max(11, q.l * k / (Math.max(p.nom.length, 5) * 0.56))); gros = Math.min(32, q.l * k / 3.2, q.h * k * 0.36);
      s += '<g data-p="' + sur(p.id) + '"' + (p.hors ? ' data-hors="1"' : "") + '><polygon points="' + pts + '" stroke="' + (p.hors ? "#777" : "#111") + '" stroke-width="' + (p.id === piece ? 5 : p.hors ? 1.5 : 2.5) + '" fill="' + (p.id === piece ? "#ccc" : "#fff") + '"' + (p.hors ? ' stroke-dasharray="6 5"' : "") + "/>";
      sous = p.activite || (p.ouvert ? "ouvert" : "");
      q.x = q.x * k + dx; q.y = q.y * k + dy;
      if (p.mesure) {
        s += txt(q.x, q.y - gros * 0.42, nom, false, p.nom) + txt(q.x, q.y + gros * 0.6, gros, true, deg(p.temp));
        if (sous && q.h * k > 62) { s += txt(q.x, q.y + gros * 0.6 + 15, 13, false, sous); }
      } else { s += txt(q.x, q.y + nom * 0.35, nom, false, p.nom); }
      if (allumee(p)) { x1 = -1e9; y1 = 1e9; for (j = 0; j < c.length; j++) { x1 = Math.max(x1, c[j][0]); y1 = Math.min(y1, c[j][1]); } s += '<circle cx="' + (x1 * k + dx - 13) + '" cy="' + (y1 * k + dy + 13) + '" r="5.500" fill="#111"/>'; }
      s += "</g>";
    }
    s = '<svg width="568" height="' + h + '" viewBox="0 0 568 ' + h + '" font-family="Amazon Ember,Arial,sans-serif">' + s + "</svg>";
    if (s === dessine) { return; }      // rien de neuf : l'encre électronique ne clignote pas
    dessine = s; $("plan").innerHTML = s;
    gs = $("plan").getElementsByTagName("g");
    for (i = 0; i < gs.length; i++) { if (!gs[i].getAttribute("data-hors")) { gs[i].onclick = choisir(gs[i].getAttribute("data-p")); } }
  }
  function choisir(id) { return function () { piece = id; quoi = null; touche = false; effacerMsg(); afficher(); }; }

  /* ---------- appareil réglé par − et + : au choix quand la pièce a un thermostat et une thermopompe ---------- */
  function deux(p) { return !!(p.thermostat && p.thermostat.reglable && p.thermopompe && p.thermopompe.reglable); }
  function appareil(p) {
    if (!deux(p)) { quoi = p.thermopompe && p.thermopompe.reglable ? "thermopompe" : p.thermostat ? "thermostat" : p.thermopompe ? "thermopompe" : null; } else if (!quoi) { quoi = "thermopompe"; }
    return quoi ? p[quoi] : null;
  }

  /* ---------- affichage ---------- */
  function lesEtages() {
    var cle = JSON.stringify([etage, maison.etages.length]), b = $("etages"), i, x, l = Math.floor((568 + 2 * (maison.etages.length - 1)) / maison.etages.length);
    for (i = 0; i < maison.etages.length; i++) { cle += maison.etages[i].nom; }
    if (b.getAttribute("data-cle") === cle) { return; }
    b.setAttribute("data-cle", cle); b.innerHTML = "";
    for (i = 0; i < maison.etages.length; i++) {
      x = document.createElement("button"); x.textContent = maison.etages[i].nom; x.style.width = l + "px"; x.className = maison.etages[i].id === etage ? "sel" : "";
      x.onclick = (function (id) { return function () { etage = id; piece = null; quoi = null; touche = false; effacerMsg(); afficher(); }; })(maison.etages[i].id);
      b.appendChild(x);
    }
  }
  function afficher() {
    var e, i, p, l, s, regle, lum, t;
    if (!maison || !maison.configuree) { return; }
    for (i = 0; i < maison.etages.length; i++) { if (!etage && /rez|principal/i.test(maison.etages[i].nom)) { etage = maison.etages[i].id; } }
    if (!lEtage()) { etage = maison.etages[0].id; }
    e = lEtage();
    for (i = 0; !laPiece() && i < e.pieces.length; i++) { if (!e.pieces[i].hors) { piece = e.pieces[i].id; } }
    lesEtages(); dessiner();
    texte("date", maison.date); texte("ext", deg(maison.exterieur)); poser($("ext-i"), maison.icone || "", 48); texte("ext-sub", maison.ciel || "dehors");
    $("ciel").style.display = maison.exterieur === null && !maison.icone ? "none" : "block";
    p = laPiece(); $("panneau").style.visibility = p ? "visible" : "hidden";
    if (p) {
      t = appareil(p); regle = !!(t && t.reglable); l = p.lumieres || []; lum = l.length > 0 && maison.commandes;
      if (!touche || visee === null) { visee = regle ? t.consigne : null; }
      texte("nom", p.nom); texte("temp", p.mesure ? deg(p.temp) : ""); texte("degres", deg(visee));
      texte("quoi", quoi === "thermopompe" ? "Thermopompe" : "Thermostat"); $("quoi").style.display = p.thermopompe ? "block" : "none"; $("visee").className = deux(p) ? "choix" : p.thermopompe ? "nomme" : "";
      $("regl").style.display = regle ? "block" : "none"; $("appliquer").style.display = regle ? "block" : "none"; $("lumiere").style.display = lum ? "block" : "none";
      $("appliquer").className = lum ? "" : "seul"; $("lumiere").className = regle ? "" : "seul";
      texte("lumiere", allumee(p) ? "Éteindre la lumière" : "Allumer la lumière");
      if (!minuterieMsg) {
        s = [];
        if (p.activite) { s.push(p.activite === "chauffe" ? "En chauffe" : "En climatisation"); } else if (t && t.mode === "off") { s.push(quoi === "thermopompe" ? "Thermopompe éteinte" : "Thermostat éteint"); }
        if (p.ouvert) { s.push("Porte ou fenêtre ouverte"); }
        if (p.hum !== null) { s.push("Humidité " + Math.round(p.hum) + " %"); }
        for (i = 0; i < maison.infos.length && s.length < 3; i++) { s.push(maison.infos[i].nom + " : " + maison.infos[i].valeur); }
        $("sous").style.whiteSpace = "pre-line"; texte("sous", s.join("\n"));
      }
    }
    pied();
  }
  function minutesMaintenant() { return (maison.minutes + Math.max(0, Math.floor(((Date.now() + decalage) / 1000 - (maison.ts - maison.ts % 60)) / 60))) % 1440; }
  function pied() {
    var vieux = !maison || !maison.ha_ok || maison.age_s > 600 || Date.now() - dernierBon > 10 * 60000;
    $("pied").className = vieux ? "vieux" : "";
    texte("pied-g", !vieux ? "À jour à " + hm(maison.minutes) : maison && !maison.ha_ok ? "Home Assistant ne répond pas" : "Pas de nouvelles données depuis 10 min");
    if (maison) { texte("heure", hm(minutesMaintenant())); }
  }
  function effacerMsg() { if (minuterieMsg) { clearTimeout(minuterieMsg); minuterieMsg = null; } $("sous").className = ""; }
  function message(t) { effacerMsg(); $("sous").className = "msg"; texte("sous", t); minuterieMsg = setTimeout(function () { effacerMsg(); afficher(); }, 7000); }

  /* ---------- écran retourné : retenu sur l'appareil ---------- */
  function envers(v) {
    try { if (v === undefined) { return window.localStorage.getItem("envers") === "1"; } window.localStorage.setItem("envers", v ? "1" : "0"); } catch (e) { /* seulement pour cette fois */ }
    return !!v;
  }
  function tourner(v) { $("page").className = v ? "envers" : ""; $("jumeler").className = v ? "envers" : ""; }

  /* ---------- données et commandes ---------- */
  function recevoir(r) {
    if (maison && maison.version !== r.version) { window.location.reload(true); return; }   // application mise à jour : page neuve
    maison = r; decalage = r.ts * 1000 - Date.now(); dernierBon = Date.now();
    if (!r.configuree) { $("page").style.display = "none"; $("jumeler").style.display = "block"; texte("code", "Plan vide"); texte("jum-etat", "Crée d'abord le plan sur ton téléphone ou ton ordinateur."); return; }
    $("jumeler").style.display = "none"; $("page").style.display = "block"; afficher();
  }
  function lire() {
    if (demande) { return; }
    requete("GET", "api/ecran/maison?t=" + Date.now(), null, function (code, r) {
      if (code === 200 && r) { recevoir(r); } else if (code === 401) { jumeler(); } else if (maison) { pied(); } else { texte("jum-etat", "Pas de réponse, nouvel essai dans une minute."); }
    });
  }
  function envoyer(corps) {
    if (occupe) { return; }
    occupe = true; corps.piece = piece; message("Envoi…");
    requete("POST", "api/ecran/action", corps, function (code, r) {
      occupe = false;
      if (code === 200 && r) { touche = false; recevoir(r.maison); message(r.dit); }
      else if (code === 401) { jumeler(); }
      else { message(r && r.erreur ? r.erreur : "Pas envoyé : réessaie"); }
    });
  }
  function bouger(sens) { var p = laPiece(), t = p && appareil(p); if (!t || visee === null) { return; } visee = Math.max(t.min, Math.min(t.max, visee + sens * t.pas)); touche = true; effacerMsg(); texte("degres", deg(visee)); }
  function jumeler() {
    if (demande) { return; }
    $("page").style.display = "none"; $("jumeler").style.display = "block";
    requete("POST", "api/ecran/jumelage", {}, function (code, r) {
      if (code !== 200 || !r) { texte("jum-etat", r && r.erreur ? r.erreur : "Pas de réponse, nouvel essai dans une minute."); return; }
      demande = r.demande; texte("code", r.code.slice(0, 3) + " " + r.code.slice(3)); texte("jum-etat", "Le code est valide 10 minutes.");
      setTimeout(verifier, 4000);
    });
  }
  function verifier() {
    requete("POST", "api/ecran/jumelage/etat", { demande: demande }, function (code, r) {
      if (code === 200 && r && r.etat === "ok") { demande = null; lire(); }
      else if (code === 200 && r && r.etat === "expire") { demande = null; jumeler(); }
      else { setTimeout(verifier, 4000); }
    });
  }
  $("tourner").onclick = function () { var v = $("page").className !== "envers"; envers(v); tourner(v); };
  $("moins").onclick = function () { bouger(-1); };
  $("plus").onclick = function () { bouger(1); };
  $("visee").onclick = function () { var p = laPiece(); if (p && deux(p)) { quoi = quoi === "thermopompe" ? "thermostat" : "thermopompe"; touche = false; effacerMsg(); afficher(); } };
  $("appliquer").onclick = function () { if (visee !== null) { envoyer({ action: "consigne", appareil: quoi, valeur: visee }); } };
  $("lumiere").onclick = function () { var p = laPiece(); if (p) { envoyer({ action: "lumiere", valeur: !allumee(p) }); } };
  window.onresize = function () { dessine = ""; afficher(); };
  document.addEventListener("visibilitychange", function () { if (!document.hidden) { lire(); } }, false);
  tourner(envers()); lire();
  // heure et données : une fois par minute, pile au changement de minute (heure du serveur)
  function battre() { if (maison) { pied(); } lire(); prochain(); }
  function prochain() { setTimeout(battre, 60000 - (Date.now() + decalage) % 60000 + 300); }
  setTimeout(prochain, 5000);
})();
