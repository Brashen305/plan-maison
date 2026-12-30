"use strict";
/* Vue 3D : le même plan, en relief. Tout est calculé ici à partir des pièces de maison.yaml : aucune image à préparer,
   et ça marche pour n'importe quelle maison. Affichage seulement : toucher une pièce ouvre le même panneau que le plan. */
const Vue3D = (() => {
  const iso = (x, y, h = 0) => [(x - y) * .866, (x + y) * .5 - h];
  const pts = (l) => l.map((p) => iso(...p).map((v) => v.toFixed(2)).join(",")).join(" ");
  const horaire = (c) => (c.reduce((s, [x, y], i) => { const [u, v] = c[(i + 1) % c.length]; return s + x * v - u * y; }, 0) > 0 ? c : [...c].reverse());
  const dedans = (c, x, y) => c.reduce((r, [a, b], i) => { const [u, v] = c[(i + 1) % c.length]; return (b > y) !== (v > y) && x < a + (y - b) / (v - b) * (u - a) ? !r : r; }, false);

  /* chaque côté d'une pièce, coupé là où une autre pièce commence ou finit : { a, b, n, fond, dehors } */
  function cotes(p, autres) {
    const c = horaire(coins(p)), r = [];
    c.forEach((a, i) => {
      const b = c[(i + 1) % c.length], L = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (L < .01) return;
      const d = [(b[0] - a[0]) / L, (b[1] - a[1]) / L], n = [d[1], -d[0]], t = new Set([0, L]);
      for (const o of autres) for (const [x, y] of coins(o)) { const k = (x - a[0]) * d[0] + (y - a[1]) * d[1]; if (k > .05 && k < L - .05) t.add(k); }
      const l = [...t].sort((u, v) => u - v);
      for (let k = 0; k + 1 < l.length; k++) {
        const m = (l[k] + l[k + 1]) / 2, x = a[0] + d[0] * m + n[0] * .3, y = a[1] + d[1] * m + n[1] * .3;
        r.push({ a: [a[0] + d[0] * l[k], a[1] + d[1] * l[k]], b: [a[0] + d[0] * l[k + 1], a[1] + d[1] * l[k + 1]], d, n, fond: n[0] + n[1] < -.01, dehors: !autres.some((o) => dedans(coins(o), x, y)) });
      }
    });
    return r;
  }

  /* s : le <svg> ; ps : les pièces de l'étage ; choisie : identifiant ; ouvrir(id) */
  function dessiner(s, ps, choisie, ouvrir) {
    const vraies = ps.filter((p) => !p.hors), bs = ps.map(boite), T = Math.max(...bs.map((b) => b.X)) - Math.min(...bs.map((b) => b.x)), U = Math.max(...bs.map((b) => b.Y)) - Math.min(...bs.map((b) => b.y));
    const g = Math.max(T, U) / 100, H = 10 * g, E = .9 * g, BAS = 1.6 * g, SOL = -4 * g;                 // mur du fond, épaisseur, muret de devant, dalle
    const tous = ps.flatMap((p) => coins(p).flatMap(([x, y]) => [iso(x, y, H), iso(x, y, SOL)])), xs = tous.map((q) => q[0]), ys = tous.map((q) => q[1]), m = 2.5 * g;
    const x0 = Math.min(...xs) - m, y0 = Math.min(...ys) - m, W = Math.max(...xs) - x0 + m, Z = Math.max(...ys) - y0 + m;
    s.setAttribute("viewBox", `${x0} ${y0} ${W} ${Z}`);
    const px = Math.max(W / (s.clientWidth || 600), Z / (innerHeight * (innerWidth <= 820 ? .44 : .74)));                            // unités par pixel : le texte garde sa taille à l'écran
    s.innerHTML = `<defs>
      <radialGradient id="v3-chaud"><stop offset="0" stop-color="#ff7a2d" stop-opacity=".95"/><stop offset="1" stop-color="#ff7a2d" stop-opacity=".12"/></radialGradient>
      <radialGradient id="v3-froid"><stop offset="0" stop-color="#3fa6ff" stop-opacity=".9"/><stop offset="1" stop-color="#3fa6ff" stop-opacity=".1"/></radialGradient>
      <radialGradient id="v3-lampe"><stop offset="0" stop-color="#fff3b8" stop-opacity=".95"/><stop offset="1" stop-color="#ffd34d" stop-opacity="0"/></radialGradient>
      <pattern id="v3-planches" width="${12 * g}" height="${6 * g}" patternUnits="userSpaceOnUse" patternTransform="matrix(.866 .5 -.866 .5 0 0)"><path d="M0 0H${12 * g}M0 ${3 * g}H${12 * g}M${4 * g} 0V${3 * g}M${9 * g} ${3 * g}V${6 * g}" fill="none" stroke="#3b2a18" stroke-opacity=".2" stroke-width="${.3 * g}"/></pattern></defs>`;
    const face = (l, classe) => svg("polygon", { points: pts(l), class: classe });
    const etiquettes = svg("g", { class: "v3-etiquettes" });
    const ordre = [...ps].sort((a, b) => (b.hors || 0) - (a.hors || 0) || (boite(a).x + boite(a).y) - (boite(b).x + boite(b).y));
    for (const p of ordre) {
      const c = horaire(coins(p)), sol = p.hors ? -1.6 * g : 0, G = svg("g", { class: `v3-p${p.hors ? " hors" : ""}${p.id === choisie ? " sel" : ""}`, "data-id": p.id });
      const l = cotes(p, vraies.filter((o) => o !== p)), aSol = c.map(([x, y]) => [x, y, sol]);
      for (const k of l) if (!k.fond && (k.dehors || p.hors)) G.append(face([[...k.a, sol], [...k.b, sol], [...k.b, SOL], [...k.a, SOL]], `v3-dalle ${Math.abs(k.n[0]) > Math.abs(k.n[1]) ? "d" : "g"}`));
      const f = face(aSol, "v3-sol"); if (!p.hors) f.style.fill = couleur(p.temp); G.append(f, face(aSol, "v3-planches"));
      if (!p.hors) {
        const chaud = p.activite && p.activite !== "climatise";
        if (p.lumieres?.some((x) => x.allume)) G.append(face(aSol, "v3-lampe"));
        if (p.activite) G.append(face(aSol, chaud ? "v3-chaud" : "v3-froid"));
        for (const k of l) {
          const cote = Math.abs(k.n[0]) > Math.abs(k.n[1]) ? "d" : "g", e = E * (k.dehors ? 1 : .5), h = k.fond ? (k.dehors ? H : H * .62) : BAS;
          if (k.fond) {
            G.append(face([[...k.a, 0], [...k.b, 0], [...k.b, h], [...k.a, h]], `v3-mur ${cote}`));
            const o = k.dehors ? 1 : -1, A = [k.a[0] - (k.dehors ? k.d[0] * e : 0), k.a[1] - (k.dehors ? k.d[1] * e : 0)], B = [k.b[0] + (k.dehors ? k.d[0] * e : 0), k.b[1] + (k.dehors ? k.d[1] * e : 0)];
            G.append(face([[...A, h], [...B, h], [B[0] + k.n[0] * e * o, B[1] + k.n[1] * e * o, h], [A[0] + k.n[0] * e * o, A[1] + k.n[1] * e * o, h]], "v3-haut"));
          }
        }
        for (const k of l) if (!k.fond && k.dehors) {
          const i = (q) => [q[0] - k.n[0] * E, q[1] - k.n[1] * E, BAS];
          G.append(face([[...k.a, 0], [...k.b, 0], [...k.b, BAS], [...k.a, BAS]], `v3-dalle ${Math.abs(k.n[0]) > Math.abs(k.n[1]) ? "d" : "g"}`), face([[...k.a, BAS], [...k.b, BAS], i(k.b), i(k.a)], "v3-haut"));
        }
        if (p.id === choisie) G.append(face(aSol, "v3-contour"));
        G.setAttribute("tabindex", "0"); G.setAttribute("role", "button"); G.setAttribute("aria-label", `${p.nom}${p.temp != null ? `, ${deg(p.temp)}` : ""}`);
        G.onclick = () => ouvrir(p.id); G.onkeydown = (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); ouvrir(p.id); } };
      }
      s.append(G);
      /* étiquette : le nom seulement s'il y a la place */
      const q = centre(p), [cx, cy] = iso(q.x, q.y, sol), grand = !p.hors && W / px > 560, t = p.mesure && !p.hors ? deg(p.temp) : "", haut = 15 * px, petit = 12 * px;
      if (p.hors) { const M = Math.max(...vraies.map((o) => centre(o).x + centre(o).y), -1e9); if (W / px > 560 && q.x + q.y > M) etiquettes.append(svg("text", { x: cx, y: cy, class: "v3-dehors", "font-size": petit }, p.nom)); continue; }
      const n = grand || !t ? p.nom : "", l1 = Math.max(n.length * petit * .54, t.length * haut * .62) + 16 * px, h1 = (n && t ? 40 : 26) * px;
      const e = svg("g", { class: `v3-etq${p.activite ? (p.activite === "climatise" ? " froid" : " chaud") : ""}${p.id === choisie ? " sel" : ""}` });
      e.append(svg("rect", { x: cx - l1 / 2, y: cy - h1 / 2, width: l1, height: h1, rx: Math.min(h1 / 2, 13 * px), "stroke-width": 1.4 * px }));
      if (n) e.append(svg("text", { x: cx, y: cy + (t ? -5 : 4) * px, "font-size": petit }, n));
      if (t) e.append(svg("text", { x: cx, y: cy + (n ? 13 : 5.5) * px, "font-size": haut, class: "t" }, t));
      etiquettes.append(e);
    }
    s.append(etiquettes);
  }
  return { dessiner, cotes };
})();
