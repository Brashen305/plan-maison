"use strict";
const $ = (s) => document.querySelector(s), SVG = "http://www.w3.org/2000/svg";
let maison = null, etage = null, piece = null, visee = {}, touche = false, edition = null, choix = {}, prochain = 0;

/* « plan » ou « 3d », gardé sur cet appareil ; on modifie toujours le plan à plat */
let vue = "plan";
try { vue = localStorage.getItem("vue") === "3d" ? "3d" : "plan"; } catch { /* stockage refusé */ }
const voir = (v) => { vue = v; try { localStorage.setItem("vue", v); } catch { /* idem */ } afficher(); };
const ouvrir = (id) => { piece = id; touche = false; afficher(); };

const deg = (v) => v == null ? "–" : v.toFixed(1).replace(".", ",").replace("-", "−") + "°";
const el = (nom, attrs = {}, ...enfants) => {
  const e = document.createElement(nom);
  for (const [k, v] of Object.entries(attrs)) k.startsWith("on") ? e[k] = v : k === "classe" ? e.className = v : v === true ? e.setAttribute(k, "") : v != null && v !== false && e.setAttribute(k, v);
  e.append(...enfants.filter((x) => x != null));
  return e;
};
const svg = (nom, attrs = {}, texte) => {
  const e = document.createElementNS(SVG, nom);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (texte != null) e.textContent = texte;
  return e;
};
async function api(methode, chemin, corps) {
  const r = await fetch(chemin, {method: methode, headers: corps ? {"Content-Type": "application/json"} : {}, body: corps ? JSON.stringify(corps) : undefined});
  if (r.status === 401) { location.reload(); throw new Error("Accès refusé"); }
  const d = await r.json();
  if (!r.ok) throw new Error(d.erreur || "Demande refusée");
  return d;
}
let minuterie;
function avis(t) { const a = $("#avis"); a.textContent = t; a.hidden = false; clearTimeout(minuterie); minuterie = setTimeout(() => a.hidden = true, 4500); }
const essayer = async (f) => { try { return await f(); } catch (e) { avis(e.message); } };

/* ---------- couleurs : bleu (15° et moins) à orange (25° et plus) ; la température est toujours écrite */
const ECHELLE = [[15, [150, 190, 232]], [18, [203, 222, 232]], [20, [236, 235, 220]], [22, [248, 214, 168]], [25, [240, 160, 110]]];
function couleur(t) {
  if (t == null) return "var(--vide)";
  if (t <= 15) return `rgb(${ECHELLE[0][1]})`;
  for (let i = 1; i < ECHELLE.length; i++) {
    const [a, ca] = ECHELLE[i - 1], [b, cb] = ECHELLE[i];
    if (t <= b) return `rgb(${ca.map((x, k) => Math.round(x + (cb[k] - x) * (t - a) / (b - a)))})`;
  }
  return `rgb(${ECHELLE.at(-1)[1]})`;
}
const coins = (p) => p.points || [[p.x, p.y], [p.x + p.l, p.y], [p.x + p.l, p.y + p.h], [p.x, p.y + p.h]];
function boite(p) { const c = coins(p), xs = c.map((q) => q[0]), ys = c.map((q) => q[1]); return {x: Math.min(...xs), y: Math.min(...ys), X: Math.max(...xs), Y: Math.max(...ys)}; }
/* centre de l'étiquette : le milieu de la plus large bande horizontale, pour qu'une pièce en L garde son texte à l'intérieur */
function centre(p) {
  if (!p.points) return {x: p.x + p.l / 2, y: p.y + p.h / 2, l: p.l, h: p.h};
  const b = boite(p), c = p.points;
  let m = null;
  for (let k = 1; k < 12; k++) {
    const y = b.y + (b.Y - b.y) * k / 12, xs = [];
    c.forEach((a, i) => { const d = c[(i + 1) % c.length]; if ((a[1] > y) !== (d[1] > y)) xs.push(a[0] + (y - a[1]) / (d[1] - a[1]) * (d[0] - a[0])); });
    xs.sort((u, v) => u - v);
    for (let i = 0; i + 1 < xs.length; i += 2) {
      const l = xs[i + 1] - xs[i], d = Math.abs(k - 6);
      if (!m || l > m.l + .01 || (l > m.l - .01 && d < m.d)) m = {x: (xs[i] + xs[i + 1]) / 2, y, l, d, h: (b.Y - b.y) * .6};
    }
  }
  return m || {x: (b.x + b.X) / 2, y: (b.y + b.Y) / 2, l: b.X - b.x, h: b.Y - b.y};
}
const courant = () => (edition ? edition.etages : maison?.etages || []).find((e) => e.id === etage);

function dessiner() {
  const s = $("#plan"), e = courant(), ps = e?.pieces || [];
  $("#vues").hidden = !!edition || !ps.length;
  s.replaceChildren(); $("#cadre").classList.toggle("en3d", vue === "3d" && !edition && ps.length > 0);
  $("#vide").hidden = ps.length > 0; s.style.display = ps.length ? "" : "none";
  if (!ps.length) { $("#vide").textContent = edition ? "Étage vide : ajoute une pièce dans le panneau." : "Aucune pièce sur cet étage."; return; }
  if (vue === "3d" && !edition) { Vue3D.dessiner(s, ps, piece, ouvrir); return; }
  const bs = ps.map(boite), x = Math.min(...bs.map((b) => b.x)), y = Math.min(...bs.map((b) => b.y)), X = Math.max(...bs.map((b) => b.X)), Y = Math.max(...bs.map((b) => b.Y));
  const m = edition ? 4 : .6, k = Math.max(X - x, Y - y) / 100;                       // k : épaisseur des traits, selon la taille de la maison
  if (!edition?.glisse) s.setAttribute("viewBox", `${x - m} ${y - m} ${X - x + 2 * m} ${Y - y + 2 * m}`);
  for (const p of [...ps].sort((a, b) => (b.hors || 0) - (a.hors || 0) || (a.id === piece) - (b.id === piece))) {
    const c = centre(p), t = p.temp, g = svg("g", {class: `p${p.hors ? " hors" : ""}${p.id === piece ? " sel" : ""}${t == null ? " sansmesure" : ""}`, "data-id": p.id});
    g.append(svg("polygon", {class: "f", points: coins(p).map((q) => q.join(",")).join(" "), "stroke-width": p.id === piece ? k * 1.5 : k * .8, style: `fill:${couleur(t)}`}));
    const bas = c.l < 1.15 * c.h && c.l < 22 * k, lt = Math.min(c.l / (Math.max(p.nom.length, 6) * .56), c.h * .2, 3.4 * k), gros = Math.min(c.l / 3.5, c.h * .34, 6.6 * k);
    const y0 = c.y + (edition || !p.mesure ? lt * .35 : -gros * .42);
    g.append(svg("text", {x: c.x, y: y0, "font-size": lt.toFixed(2)}, p.nom));
    if (!edition && p.mesure) {
      g.append(svg("text", {class: "t", x: c.x, y: c.y + gros * .62, "font-size": gros.toFixed(2)}, deg(t)));
      const sous = p.activite ? `${p.activite} → ${deg(p.vise)}` : p.ouvert ? "ouvert" : p.vise != null ? `→ ${deg(p.vise)}` : "";
      if (sous) g.append(svg("text", {class: p.activite === "climatise" ? "f1" : p.activite || p.ouvert ? "c" : "", x: c.x, y: c.y + gros * .62 + lt * 1.35, "font-size": (lt * .86).toFixed(2)}, sous));
    }
    if (!edition && p.lumieres?.some((l) => l.allume)) { const b = boite(p); g.append(svg("circle", {class: "lampe", cx: b.X - 2.6 * k, cy: b.y + 2.6 * k, r: 1.3 * k, "stroke-width": k * .3})); }
    if (!p.hors || edition) {
      g.setAttribute("tabindex", "0"); g.setAttribute("role", "button");
      g.setAttribute("aria-label", `${p.nom}${!edition && t != null ? `, ${deg(t)}` : ""}${!edition && p.lumieres?.some((l) => l.allume) ? ", lumière allumée" : ""}`);
      if (edition) g.onpointerdown = (ev) => glisser(ev, p, false); else g.onclick = () => ouvrir(p.id);
      g.onkeydown = (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); ouvrir(p.id); } else if (edition) deplacer(ev, p); };
    }
    s.append(g);
    if (edition && p.id === piece && !p.points) {
      const r = svg("rect", {class: "poignee", x: p.x + p.l - 1.6 * k, y: p.y + p.h - 1.6 * k, width: 3.2 * k, height: 3.2 * k, "stroke-width": k * .5});
      r.onpointerdown = (ev) => glisser(ev, p, true);
      s.append(r);
    }
  }
}

/* ---------- affichage courant */
function afficher() {
  const v = maison;
  if (!v) return;
  if (!edition) {
    $("#nom").textContent = v.nom || "Plan de maison";
    $("#etat").className = v.ha_ok ? "" : "mal";
    $("#etat").textContent = v.ha_ok ? v.date + (v.demo ? " · démonstration" : "") : v.erreur || "En attente de Home Assistant…";
    $("#dehors").replaceChildren(...(v.exterieur != null ? [el("b", {}, deg(v.exterieur)), v.ciel || "dehors"] : []));
  }
  $("#version").textContent = `v${v.version}`;
  if (!v.configuree && !edition) { bienvenue(); return; }
  const l = edition ? edition.etages : v.etages;
  if (!l.some((e) => e.id === etage)) { etage = (l.find((e) => /rez|principal|1er/i.test(e.nom)) || l[0]).id; piece = null; }
  if (!courant().pieces.some((p) => p.id === piece)) piece = edition ? null : (courant().pieces.find((p) => !p.hors) || {}).id;
  $("#etages").replaceChildren(...l.map((e) => el("button", {"aria-current": String(e.id === etage), onclick: () => { etage = e.id; piece = null; touche = false; afficher(); }}, e.nom)));
  $("#vues").replaceChildren(...[["plan", "Plan"], ["3d", "3D"]].map(([v, n]) => el("button", {"aria-pressed": String(v === vue), onclick: () => voir(v)}, n)));
  $("#modifier").hidden = $("#ecrans").hidden = !!edition;
  dessiner();
  edition ? panneauEdition() : panneau();
}
const MODES = {off: "Arrêt", heat: "Chauffage", cool: "Clim", heat_cool: "Chaud et froid", auto: "Auto", dry: "Déshum.", fan_only: "Ventilation"};
/* réglage d'un appareil de la pièce : « thermostat » ou « thermopompe » */
function reglage(p, quoi) {
  const t = p[quoi], r = [];
  if (!t) return r;
  if (p.thermostat && p.thermopompe) r.push(el("h3", {}, quoi === "thermostat" ? "Thermostat" : "Thermopompe"));
  if (t.action === "heating") r.push(el("p", {classe: "chaud"}, "En chauffe"));
  if (t.action === "cooling") r.push(el("p", {classe: "froid"}, "En climatisation"));
  if (t.modes?.length) r.push(el("div", {classe: "modes"}, ...t.modes.map((m) => el("button", {"aria-pressed": String(m === t.mode), onclick: () => m !== t.mode && commander({action: "mode", valeur: m})}, MODES[m]))));
  if (t.reglable) {
    if (!touche || visee[quoi] == null) visee[quoi] = t.consigne;
    const nom = quoi === "thermostat" ? "le thermostat" : "la thermopompe", o = el("output", {}, deg(visee[quoi])), b = el("button", {classe: "fort large", onclick: () => commander({action: "consigne", appareil: quoi, valeur: visee[quoi]})}, "Appliquer");
    const bouger = (s) => { visee[quoi] = Math.max(t.min, Math.min(t.max, visee[quoi] + s * t.pas)); touche = true; o.textContent = deg(visee[quoi]); b.disabled = visee[quoi] === t.consigne; };
    b.disabled = visee[quoi] === t.consigne;
    r.push(el("div", {classe: "regle"}, el("button", {"aria-label": `Baisser ${nom}`, onclick: () => bouger(-1)}, "−"), o, el("button", {"aria-label": `Monter ${nom}`, onclick: () => bouger(1)}, "+")), b);
  } else if (t.mode == null) r.push(el("p", {classe: "doux"}, "Hors ligne"));
  else if (t.mode === "off") r.push(el("p", {classe: "doux"}, quoi === "thermostat" ? "Thermostat éteint" : "Éteinte"));
  else if (t.consigne != null) r.push(el("p", {classe: "doux"}, `Consigne ${deg(t.consigne)}`));
  else if (t.mode !== "dry" && t.mode !== "fan_only") r.push(el("p", {classe: "doux"}, "Deux consignes (chaud et froid) : à régler dans Home Assistant"));
  return r;
}
function panneau() {
  const p = courant().pieces.find((x) => x.id === piece), a = $("#panneau"), v = maison;
  if (a.dataset.vue === "ecrans" || a.contains(document.activeElement) && a.dataset.piece === piece && touche) return;
  a.dataset.piece = piece;
  if (!p) { a.replaceChildren(el("p", {classe: "doux"}, "Touche une pièce pour la voir et la régler.")); return; }
  const l = courant().pieces.filter((x) => !x.hors), aller = (s) => ouvrir(l[(l.indexOf(p) + s + l.length) % l.length].id);
  const r = [el("div", {classe: "titre"}, el("h2", {}, p.nom), ...(l.length > 1 ? [el("button", {"aria-label": "Pièce précédente", onclick: () => aller(-1)}, "‹"), el("button", {"aria-label": "Pièce suivante", onclick: () => aller(1)}, "›")] : []))];
  if (p.mesure) r.push(el("div", {classe: "temp"}, deg(p.temp)));
  r.push(...reglage(p, "thermopompe"), ...(p.thermostat && p.thermopompe ? [el("hr")] : []), ...reglage(p, "thermostat"));
  if (p.lumieres) {
    r.push(el("hr"));
    for (const l of p.lumieres) r.push(el("button", {classe: "lum", "aria-pressed": String(!!l.allume), disabled: l.allume == null || !v.commandes, onclick: () => commander({action: "lumiere", lumiere: l.id, valeur: !l.allume})},
      el("span", {}, l.nom), el("span", {}, l.allume == null ? "hors ligne" : l.allume ? "Allumée" : "Éteinte")));
  }
  const d = [];
  if (p.hum != null) d.push(["Humidité", `${Math.round(p.hum)} %`]);
  if (p.ouvert) d.push(["Porte ou fenêtre", "ouverte"]);
  if (p.mouvement) d.push(["Mouvement", "en ce moment"]);
  for (const i of v.infos) d.push([i.nom, i.valeur]);
  if (d.length) r.push(el("dl", {}, ...d.flatMap(([a, b]) => [el("dt", {}, a), el("dd", {}, b)])));
  a.replaceChildren(...r);
}
async function commander(c) {
  await essayer(async () => { const r = await api("POST", "api/action", {piece, ...c}); touche = false; maison = r.maison; document.activeElement?.blur(); afficher(); avis(r.dit); });
}
function bienvenue() {
  $("#etages").replaceChildren(); $("#plan").style.display = "none"; $("#vide").hidden = false; $("#modifier").hidden = $("#ecrans").hidden = true;
  $("#vide").textContent = maison.erreur_config || "Ton plan apparaîtra ici.";
  const lancer = (proposer) => essayer(async () => {
    const r = proposer ? await api("POST", "api/proposer", {}) : {...await api("GET", "api/config"), config: {nom: "Maison", commandes: true, limites: {min: 10, max: 25}, infos: [], etages: [{id: "rdc", nom: "Rez-de-chaussée", pieces: []}]}};
    commencer(r);
  });
  $("#panneau").replaceChildren(el("h2", {}, "Créer le plan"), el("p", {}, "Je peux partir des étages et des zones de Home Assistant : chaque zone devient une pièce, avec ses capteurs. Tu les places ensuite à la souris."),
    el("button", {classe: "fort large", onclick: () => lancer(true)}, "Partir de Home Assistant"), el("button", {classe: "large", onclick: () => lancer(false)}, "Partir d'une page blanche"));
}

/* ---------- éditeur */
function commencer(r) { edition = structuredClone(r.config); choix = r.choix; piece = null; delete $("#panneau").dataset.vue; afficher(); }
const demi = (v) => Math.round(v * 2) / 2;
function glisser(ev, p, taille) {
  ev.preventDefault();
  if (piece !== p.id) { piece = p.id; afficher(); }
  const s = $("#plan"), pt = (e) => new DOMPoint(e.clientX, e.clientY).matrixTransform(s.getScreenCTM().inverse()), d = pt(ev), o = structuredClone(p);
  edition.glisse = true;
  const bouge = (e) => {
    const q = pt(e), dx = demi(q.x - d.x), dy = demi(q.y - d.y);
    if (taille) { p.l = Math.max(1, o.l + dx); p.h = Math.max(1, o.h + dy); }
    else if (p.points) p.points = o.points.map(([x, y]) => [x + dx, y + dy]);
    else { p.x = o.x + dx; p.y = o.y + dy; }
    dessiner();
  };
  const fin = () => { removeEventListener("pointermove", bouge); removeEventListener("pointerup", fin); removeEventListener("pointercancel", fin); if (edition) { delete edition.glisse; afficher(); } };
  addEventListener("pointermove", bouge); addEventListener("pointerup", fin); addEventListener("pointercancel", fin);
}
function deplacer(ev, p) {
  const v = {ArrowLeft: [-.5, 0], ArrowRight: [.5, 0], ArrowUp: [0, -.5], ArrowDown: [0, .5]}[ev.key];
  if (!v) return;
  ev.preventDefault();
  if (p.points) p.points = p.points.map(([x, y]) => [x + v[0], y + v[1]]);
  else if (ev.shiftKey) { p.l = Math.max(1, p.l + v[0]); p.h = Math.max(1, p.h + v[1]); }
  else { p.x += v[0]; p.y += v[1]; }
  piece = p.id; afficher(); document.querySelector(`[data-id="${p.id}"]`)?.focus();
}
const neuf = (base) => { const pris = new Set(edition.etages.flatMap((e) => [e.id, ...e.pieces.map((p) => p.id)])); let n = 1; while (pris.has(base + n)) n++; return base + n; };
function panneauEdition() {
  const a = $("#panneau"), e = courant(), p = e.pieces.find((x) => x.id === piece), champ = (nom, entree) => { const i = "c" + Math.random().toString(36).slice(2); entree.id = i; return [el("label", {for: i}, nom), entree]; };
  const texte = (o, c, suite) => el("input", {value: o[c] ?? "", maxlength: 40, onchange: (ev) => { o[c] = ev.target.value.trim() || o[c]; suite?.(); afficher(); }});
  const nombre = (c) => el("input", {type: "number", step: .5, value: p[c], onchange: (ev) => { const v = parseFloat(ev.target.value); if (Number.isFinite(v)) p[c] = c === "l" || c === "h" ? Math.max(.5, v) : v; afficher(); }});
  const liste = (o, c, genre) => el("select", {onchange: (ev) => { ev.target.value ? o[c] = ev.target.value : delete o[c]; }}, el("option", {value: ""}, "Aucun"),
    ...(o[c] && !(choix[genre] || []).some((x) => x.id === o[c]) ? [el("option", {value: o[c], selected: true}, o[c])] : []), ...(choix[genre] || []).map((x) => el("option", {value: x.id, selected: x.id === o[c]}, x.nom)));
  const plusieurs = (c) => {
    const pris = p[c] || [], s = el("select", {onchange: (ev) => { if (ev.target.value) { p[c] = [...pris, ev.target.value]; afficher(); } }}, el("option", {value: ""}, "Ajouter…"), ...(choix[c] || []).filter((x) => !pris.includes(x.id)).map((x) => el("option", {value: x.id}, x.nom)));
    return {s, puces: el("div", {}, ...pris.map((i) => { const n = choix[c]?.find((x) => x.id === i)?.nom || i; return el("span", {classe: "puce"}, n, el("button", {"aria-label": `Retirer ${n}`, onclick: () => { p[c] = pris.filter((x) => x !== i); afficher(); }}, "×")); }))};
  };
  const ajouter = () => { const b = e.pieces.map(boite), i = neuf("piece_"); e.pieces.push({id: i, nom: "Nouvelle pièce", x: b.length ? Math.max(...b.map((q) => q.X)) : 0, y: b.length ? Math.min(...b.map((q) => q.y)) : 0, l: 12, h: 10}); piece = i; afficher(); };
  const r = [];
  if (p) {
    const lum = plusieurs("lumieres"), ouv = plusieurs("ouvertures");
    r.push(el("h2", {}, "Pièce"), ...champ("Nom", texte(p, "nom")));
    if (p.points) r.push(el("p", {classe: "doux"}, "Forme libre : ses coins se modifient dans maison.yaml."));
    else r.push(el("div", {classe: "quatre"}, ...[["Gauche", "x"], ["Haut", "y"], ["Largeur", "l"], ["Hauteur", "h"]].map(([n, c]) => el("div", {}, ...champ(n, nombre(c))))));
    r.push(el("label", {classe: "coche"}, el("input", {type: "checkbox", checked: p.hors, onchange: (ev) => { ev.target.checked ? p.hors = true : delete p.hors; afficher(); }}), "Dehors (terrasse, balcon)"));
    r.push(...champ("Température", liste(p, "temperature", "temperature")), ...champ("Humidité", liste(p, "humidite", "humidite")), ...champ("Thermostat", liste(p, "climate", "climate")), ...champ("Thermopompe ou climatiseur", liste(p, "thermopompe", "thermopompe")), ...champ("Mouvement", liste(p, "mouvement", "mouvement")),
      ...champ("Lumières", lum.s), lum.puces, ...champ("Portes et fenêtres", ouv.s), ouv.puces,
      el("div", {classe: "rang"}, el("button", {onclick: () => { piece = null; afficher(); }}, "Fini avec cette pièce"), el("button", {classe: "danger", onclick: () => { e.pieces = e.pieces.filter((x) => x !== p); piece = null; afficher(); }}, "Retirer la pièce")));
  } else {
    r.push(el("h2", {}, "Modifier le plan"), el("p", {classe: "doux"}, "Glisse une pièce pour la déplacer, son coin pour l'agrandir. Au clavier : flèches, et Majuscule + flèches pour la taille."),
      ...champ("Nom de la maison", texte(edition, "nom")), ...champ("Nom de l'étage", texte(e, "nom")), ...champ("Météo", liste(edition, "meteo", "meteo")),
      el("label", {classe: "coche"}, el("input", {type: "checkbox", checked: edition.commandes, onchange: (ev) => { edition.commandes = ev.target.checked; }}), "Permettre de régler depuis le plan"),
      el("div", {classe: "rang"}, el("button", {onclick: ajouter}, "Ajouter une pièce"), el("button", {onclick: () => { const i = neuf("etage_"); edition.etages.push({id: i, nom: "Nouvel étage", pieces: []}); etage = i; afficher(); }}, "Ajouter un étage"),
        edition.etages.length > 1 && !e.pieces.length ? el("button", {classe: "danger", onclick: () => { edition.etages = edition.etages.filter((x) => x !== e); afficher(); }}, "Retirer l'étage") : null));
  }
  r.push(el("hr"), el("div", {classe: "rang"}, el("button", {classe: "fort", onclick: enregistrer}, "Enregistrer"), el("button", {onclick: () => { edition = null; piece = null; afficher(); }}, "Annuler")));
  const haut = a.scrollTop; a.replaceChildren(...r); a.scrollTop = haut;
}
const enregistrer = () => essayer(async () => { await api("PUT", "api/config", edition); edition = null; await relire(); avis("Plan enregistré"); });

/* ---------- liseuses reliées */
async function ecrans() {
  const l = await api("GET", "api/ecrans"), a = $("#panneau"), code = el("input", {classe: "code", id: "code", inputmode: "numeric", maxlength: 7, autocomplete: "off"});
  a.dataset.vue = "ecrans";
  const fermer = () => { delete a.dataset.vue; afficher(); };
  a.replaceChildren(el("h2", {}, "Relier une liseuse"), el("p", {}, "Dans le navigateur de la liseuse, ouvre l'adresse de cet appareil, port 8099, suivie de /ecran. Entre ici le code affiché."),
    el("p", {classe: "doux"}, "Exemple : http://192.168.1.50:8099/ecran"), el("label", {for: "code"}, "Code à 6 chiffres"), code,
    el("button", {classe: "fort large", onclick: () => essayer(async () => { await api("POST", "api/ecrans", {code: code.value}); avis("Liseuse reliée"); await ecrans(); })}, "Relier"),
    ...(l.length ? [el("hr"), ...l.map((e) => el("p", {}, `Reliée le ${new Date(e.depuis * 1000).toLocaleDateString("fr-CA")} `, el("button", {onclick: () => essayer(async () => { await api("POST", "api/ecrans/oublier", {id: e.id}); await ecrans(); })}, "Oublier")))] : []),
    el("button", {classe: "large", onclick: fermer}, "Fermer"));
  code.focus();
}
$("#modifier").onclick = () => essayer(async () => commencer(await api("GET", "api/config")));
$("#ecrans").onclick = () => essayer(ecrans);

/* ---------- lecture */
async function relire() {
  try { maison = await api("GET", "api/maison"); if (!edition) afficher(); }
  catch (e) { $("#etat").className = "mal"; $("#etat").textContent = "Pas de réponse du serveur, nouvel essai…"; }
}
async function boucle() { clearTimeout(prochain); if (!document.hidden) await relire(); prochain = setTimeout(boucle, 10000); }
new ResizeObserver(() => { if (vue === "3d" && !edition && maison?.configuree) dessiner(); }).observe($("#cadre"));
document.addEventListener("visibilitychange", () => { if (!document.hidden) boucle(); });
boucle();
