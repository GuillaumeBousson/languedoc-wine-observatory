const small = (v) => fmt(v / 1e6, 2) + " M hl",
  err = (v) => fmt(v, 2) + " %";
function market() {
  let v = D.point_marche,
    s = v.at(-1),
    c = D.indicateurs;
  return (
    heading("02   /   Conjoncture élargie", "Récolte et débouchés") +
    kpis([
      [
        "Récolte estimée · bassin",
        "11,07 M hl",
        "+25 % sur 2025 · toutes catégories",
      ],
      ["Exportations · LR", "−4,9 %", "Volume sur 12 mois à fin septembre"],
      [
        "Grande distribution · LR",
        "−1,9 %",
        "Vins tranquilles · 12 mois à P10 2026",
      ],
    ]) +
    ins(
      "<b>Le rebond de la récolte ne garantit pas celui des sorties.</b> La DRAAF estime 3,29 M hl dans l’Aude et 4,71 M hl dans l’Hérault. Cette production totale doit être ramenée au champ AOP et IGP avant toute comparaison.",
    ) +
    card(
      "Vrac IGP · premiers contrats de 2026-2027",
      note(
        "Évolution des volumes cumulés à la semaine 17 et des prix de novembre, sur un an. Ancien Languedoc-Roussillon, ensemble des IGP.",
      ) +
        table(
          [
            "Couleur",
            "Volume contractualisé",
            "Prix en novembre",
            "Part IGP Oc dans le volume",
          ],
          v.map((a) => [
            a.couleur,
            pct(a.contrats_pct),
            pct(a.prix_nov_pct),
            err(a.part_oc_pct),
          ]),
        ) +
        note(
          "L’IGP Oc représente " +
            err(s.part_oc_pct) +
            " du volume de ces contrats. Hors Oc, les contrats évoluent de " +
            pct(s.hors_oc_pct) +
            " sur un an. Ce solde régional ne correspond ni aux seules dénominations du CIVL ni aux sorties des deux départements. Les prix de chaque couleur peuvent refléter un changement de gamme.",
        ) +
        exp("point_marche"),
    ) +
    grid(
      card(
        "Trois rythmes de commercialisation",
        bars(
          v
            .slice(0, 3)
            .map((a) => [
              a.couleur,
              a.contrats_pct,
              a.contrats_pct > 0 ? T : V,
              pct(a.contrats_pct),
            ]),
        ) +
          note(
            "Le rosé progresse en volume avec un prix moyen de novembre en retrait. Vérifier la répartition des lots avant de conclure à un effet des prix.",
          ),
      ),
      card(
        "Distillation de crise",
        bars(
          c
            .filter((x) => x.cle.startsWith("demande"))
            .map((a) => [
              a.cle.endsWith("11") ? "Aude" : "Hérault",
              a.valeur,
              V,
            ]),
        ) +
          note(
            "Demandes au 25 novembre 2026, toutes catégories confondues. Aucun retrait automatique des sorties. Les demandes, les livraisons et les volumes déjà déclarés diffèrent.",
          ),
      ),
    ) +
    card(
      "Périodes et indicateurs",
      table(
        ["Indicateur", "Période", "Niveau", "Source"],
        c.map((r) => [
          r.perimetre,
          r.periode,
          fmt(r.valeur, r.unite === "Mhl" ? 2 : 0) + " " + r.unite,
          r.source,
        ]),
      ) +
        note(
          "Les sources cliquables figurent dans Qualité. Les variations des exportations et de la distribution ne s’additionnent pas.",
        ) +
        exp("indicateurs"),
    )
  );
}
function product() {
  let d = D.fiches.filter((z) => z.annee == 2026),
    a = d.find((z) => z.produit == state.produit);
  let rows = D.stock_codes.filter(
    (z) => z.produit === a.produit && z.annee == 2026,
  );
  let codes = rows.map((z) => z.code);
  let val = (k, y) =>
    D.stock_codes.find((t) => t.code === k && t.annee == y).stock_hl;
  return (
    heading(
      "03   /   Dénominations du CIVL",
      "Stocks par produit",
      sel(
        "produit",
        "Dénomination",
        d.map((z) => z.produit),
      ),
    ) +
    kpis([
      [
        "Stock fin juillet 2026",
        a.stock_hl == null ? "Masqué" : hl(a.stock_hl),
        a.famille + " · " + a.produit,
      ],
      ["Sur un an", pct(a.variation_pct), "Même sélection de codes"],
      [
        "Codes chiffrés",
        a.publics + " / " + a.n,
        "Source DGDDI, inventaire 2026",
      ],
    ]) +
    ins(
      "Cinq dénominations du ressort du CIVL. Chaque fiche porte sur une liste fixe de codes. Les stocks des autres codes et les sorties propres à la dénomination ne sont pas estimés.",
    ) +
    card(
      a.produit + " · inventaires au 31 juillet",
      table(
        ["Code", "Couleur", "2023", "2024", "2025", "2026"],
        rows.map((z) => [
          z.code,
          z.couleur,
          ...[2023, 2024, 2025, 2026].map((y) =>
            val(z.code, y) == null ? "Masqué" : fmt(val(z.code, y), 2),
          ),
        ]),
      ) +
        note(
          "Volumes en hl. Les cases confidentielles empêchent de calculer le total de la sélection pour l’année concernée. Les éventuels codes détaillés par cépage et produits destinés à la distillation restent hors sélection.",
        ) +
        exp("stock_codes"),
    ) +
    card(
      "Évolution comparée des sélections",
      table(
        ["Dénomination", "Famille", "2025 en hl", "2026 en hl", "Évolution"],
        d.map((z) => [
          z.produit,
          z.famille,
          fmt(z.avant),
          fmt(z.stock_hl),
          pct(z.variation_pct),
        ]),
        state.produit,
      ),
    ) +
    ins(
      "Le stock des trois codes de Vallée du Paradis progresse de 6,94 % alors que les stocks IGP de l’Aude diminuent de 26,59 %. Le rosé mérite un examen des engagements par lot. Un seul produit ne représente pas l’ensemble de la filière.",
    ) +
    card(
      "Quelles dénominations sont suivies ?",
      note(
        "Le référentiel recense les 35 noms de l’article 1-1 en vigueur au 22 mai 2026 et distingue l’IGP Pays d’Oc. Les codes indiquent les seules lignes analysées. Une absence de code ne signifie pas un stock nul.",
      ) +
        '<details><summary style="cursor:pointer">Consulter le référentiel</summary>' +
        table(
          ["Dénomination", "Interprofession", "Codes retenus", "Source"],
          D.referentiel.map((a) => [
            a.produit,
            a.interprofession,
            a.codes_suivis || "Hors sélection",
            a.source,
          ]),
        ) +
        "</details>" +
        exp("referentiel"),
    )
  );
}
const curves = (hist, f, ref) => {
  let w = innerWidth < 700 ? 380 : 1000,
    h = w === 380 ? 248 : 310,
    mini = w < 500;
  let all = hist.concat(f),
    L = hist.length,
    n = all.length;
  let x = (i) => 44 + ((w - 64) * i) / (n - 1),
    vmax =
      Math.ceil(
        (1.05 *
          Math.max(...all.flatMap((a) => [a.value, a.hi || 0, a.ref || 0]))) /
          100000,
      ) * 100000,
    y = (v) => h - 32 - ((h - 58) * v) / vmax,
    mid = (x(L - 1) + x(L)) / 2;
  let svg =
    '<svg class="chart2" viewBox="0 0 ' +
    w +
    " " +
    h +
    '" role="img" aria-label="Historique observé, prévision et bornes par mois en milliers d’hectolitres">';
  for (let j = 0; j <= 4; j++) {
    let v = (vmax * j) / 4;
    svg +=
      '<path stroke="#e5e6e5" d="M40 ' +
      y(v) +
      " H" +
      (w - 12) +
      '"/><text font-size="11" x="35" y="' +
      (y(v) + 4) +
      '" text-anchor="end">' +
      fmt(v / 1000) +
      "</text>";
  }
  svg +=
    '<path stroke="#898486" stroke-dasharray="4,4" d="M' +
    mid +
    " 12 V" +
    (h - 31) +
    '"/><text x="' +
    (mid - 5) +
    '" y="12" font-size="11" text-anchor="end">Juil. 26</text>';
  let path = (data, k, start, color, dash = "") =>
    '<polyline points="' +
    data.map((r, i) => x(i + start) + "," + y(r[k])).join(" ") +
    '" fill="none" stroke="' +
    color +
    '" stroke-width="2.3" stroke-dasharray="' +
    dash +
    '"/>';
  svg +=
    '<polygon points="' +
    f
      .map((a, i) => x(i + L) + "," + y(a.hi))
      .concat(f.map((a, i) => x(i + L) + "," + y(a.lo)).reverse())
      .join(" ") +
    '" fill="#d0e9df"/>';
  svg +=
    path(hist, "value", 0, V) + path([hist.at(-1), ...f], "value", L - 1, T);
  if (ref) svg += path(f, "ref", L, "#a2651c", "5,3");
  all.forEach((v, i) => {
    if (i % (mini ? 6 : 3) == 0)
      svg +=
        '<text x="' +
        x(i) +
        '" y="' +
        (h - 10) +
        '" font-size="11" text-anchor="middle">' +
        v.date.slice(5, 7) +
        "/" +
        v.date.slice(2, 4) +
        "</text>";
    svg +=
      '<circle r="' +
      (mini ? 2.7 : 3.9) +
      '" cx="' +
      x(i) +
      '" cy="' +
      y(v.value) +
      '" fill="' +
      (i < L ? V : T) +
      '" data-label="' +
      v.date.slice(0, 7) +
      " · " +
      hl(v.value) +
      (i >= L ? " · Plage " + fmt(v.lo) + " à " + hl(v.hi) : "") +
      '"/>';
  });
  return (
    '<div class="unit">Milliers d’hectolitres</div>' +
    svg +
    '</svg><div class="leg"><b style="--cl:' +
    V +
    '">Observé</b><b style="--cl:' +
    T +
    '">Projection</b><b style="--cl:#9ecdbd">Plage mensuelle</b>' +
    (ref ? '<b style="--cl:#a2651c">Naïf</b>' : "") +
    "</div>"
  );
};
// Le premier mois affiché dépend du calendrier, les paramètres restent ceux de juillet 2026.
function expliquerCalcul(serie, modele, pas) {
  const mois = pas === 1 ? "Août 2026" : "Janvier 2027";
  const valeur = (cat, nom) =>
    D.perspectives_mensuelles.find(
      (d) => d.serie === cat && d.modele === nom && d.pas === pas,
    ).prevu_hl;
  const prev = valeur(serie, modele);
  const a = D.etats_lissage.find(
    (d) => d.serie === serie && d.modele === modele && d.pas === pas,
  );
  const effet = (x) => (x < 0 ? " − " : " + ") + fmt(Math.abs(x), 2);
  let principe, detail;
  if (a) {
    const intro = {
      "Lissage sans pic":
        "Juin et juillet 2020 sont remplacés séparément par la moyenne du même mois de 2017 à 2019. ",
      "Lissage robuste":
        "Une décomposition saisonnière robuste permet de limiter les résidus extrêmes avant de réestimer le modèle. ",
      "Lissage additif": "",
    }[modele];
    principe =
      intro +
      "Le lissage ajoute au niveau de fin juillet l’effet du mois demandé. Le poids du dernier volume désaisonnalisé dans la mise à jour du niveau est de " +
      fmt(100 * a.alpha, 1) +
      " %. Le modèle ne prolonge aucune tendance.";
    detail =
      "Niveau et effet saisonnier en hl, soit " +
      fmt(a.niveau_hl, 2) +
      effet(a.saison_hl) +
      " ≈ " +
      hl(prev) +
      ".";
  } else if (modele === "Somme des lissages") {
    principe =
      "Le niveau et les effets mensuels sont estimés séparément pour les AOP et les IGP. Les deux séries peuvent donc réagir différemment à une variation récente.";
    detail =
      fmt(valeur("AOP", "Lissage additif"), 2) +
      " hl d’AOP + " +
      fmt(valeur("IGP", "Lissage additif"), 2) +
      " hl d’IGP ≈ " +
      hl(prev) +
      ".";
  } else if (modele === "Ridge harmonique") {
    const r = D.termes_ridge.filter((d) => d.serie === serie && d.pas === pas);
    const contribution = (g) =>
      sum(
        r.filter((d) => d.famille === g),
        "contribution_hl",
      );
    principe =
      "La régression associe onze variables standardisées et une pénalité fixée à 10. Les prévisions remplacent les observations encore inconnues dans les retards et les moyennes.";
    detail =
      "Constante, retards, moyennes et cycles saisonniers en hl, soit " +
      fmt(r[0].constante_hl, 2) +
      ["Retards", "Moyennes", "Harmoniques"]
        .map((g) => effet(contribution(g)))
        .join("") +
      " ≈ " +
      hl(prev) +
      ".";
  } else if (modele.startsWith("SARIMA")) {
    const ar = D.coefficients_sarima.find(
      (d) => d.serie === serie && d.modele === modele,
    );
    principe =
      "Le SARIMA compare la variation d’un mois à celle du même mois un an plus tôt. Il tient compte des erreurs précédentes à court terme et à un an. Les coefficients estimés sont θ = " +
      fmt(ar.theta, 4) +
      " et Θ = " +
      fmt(ar.theta_saisonnier, 4) +
      ".";
    detail =
      ar.intervention_hl == null
        ? "Les mois de juin et juillet 2020 sont traités comme tous les autres mois."
        : "Un effet commun de " +
          hl(ar.intervention_hl) +
          " par mois est estimé pour juin et juillet 2020. Il vaut zéro pour les mois futurs. Ce coefficient ne mesure pas un volume distillé.";
  } else {
    const obs = D.series_stl
      .filter(
        (d) =>
          d.serie === serie && d.date.slice(5, 7) === (pas === 1 ? "08" : "01"),
      )
      .slice(-3);
    principe =
      modele === "Naïf saisonnier"
        ? "La reconduction retient la dernière observation du même mois. Cette référence permet de mesurer ce que les modèles plus complexes apportent."
        : "Les trois dernières observations du même mois ont le même poids. Une année atypique pèse donc pour un tiers dans le résultat.";
    detail =
      modele === "Naïf saisonnier"
        ? "Le volume de " +
          mois.toLowerCase().split(" ")[0] +
          " " +
          obs[2].date.slice(0, 4) +
          " était de " +
          hl(obs[2].hl) +
          "."
        : "(" +
          obs.map((o) => fmt(o.hl)).join(" + ") +
          ") ÷ 3 ≈ " +
          hl(prev) +
          ".";
  }
  return (
    '<details class="calcul"><summary>Comment fonctionne la méthode « ' +
    modele +
    " » ?</summary><p><strong>" +
    mois +
    " · " +
    hl(prev) +
    "</strong></p><p>" +
    principe +
    "</p><p>" +
    detail +
    "</p>" +
    note(
      "Les calculs conservent les valeurs avant arrondi. Les équations et les tests figurent aux pages 20 à 25 de l’étude.",
    ) +
    "</details>"
  );
}

function forecast() {
  let cat = state.zone2,
    h = +state.h;
  let l = D.reperes.filter((z) => z.serie === cat && z.horizon === h),
    models = l.map((z) => z.modele);
  if (!models.includes(state.model)) state.model = "Lissage additif";
  let q = l.find((z) => z.modele === state.model),
    r = D.performance.filter((z) => z.serie === cat && z.horizon === h),
    z = r.find((z) => z.modele === state.model && z.groupe === "Ensemble");
  let hist = D.series_stl
    .filter((z) => z.serie === cat)
    .slice(-24)
    .map((z) => ({ date: z.date, value: z.hl }));
  let f = D.courbes
    .filter((a) => a.serie === cat && a.modele === state.model && a.pas <= h)
    .map((a, i) => ({
      date: a.fin,
      value: a.prevu_hl,
      lo: a.bas,
      hi: a.haut,
      ref: hist[12 + i].value,
    }));
  return (
    heading(
      "06   /   Départ statistique en juillet 2026",
      "Volumes à six et douze mois",
      sel("zone2", "Série", ["Total", "AOP", "IGP"]) +
        sel("model", "Méthode", models) +
        sel("h", "Horizon en mois", ["6", "12"]),
    ) +
    kpis([
      [
        "Cumul projeté",
        hl(q.prevu_hl),
        h === 6 ? "Août 2026 à janvier 2027" : "Août 2026 à juillet 2027",
      ],
      [
        "Plage du cumul",
        fmt(q.bas / 1e6, 2) + " – " + fmt(q.haut / 1e6, 2),
        "Millions d’hl · cible 80 %",
      ],
      [
        "Couverture constatée",
        err(100 * z.couverture),
        Math.round(z.couverture * z.n_bandes) +
          " sur " +
          z.n_bandes +
          " cumuls évaluables",
      ],
    ]) +
    card(
      "Deux ans d’historique et trajectoire projetée",
      curves(hist, f, state.model !== "Naïf saisonnier") +
        note(
          "Les bornes de chaque mois utilisent ses propres erreurs historiques. Elles ne s’additionnent pas. Les intervalles peuvent exclure une estimation centrale biaisée.",
        ) +
        expliquerCalcul(cat, state.model, 1),
    ) +
    ins(
      "Il s’agit d’un exercice rétrospectif arrêté à juillet 2026. Tous les mois suivants restent projetés, même les mois déjà écoulés. Les publications d’automne éclairent la vue Scénarios.",
    ) +
    card(
      "Détail des projections en hl",
      table(
        ["Mois", "Projection", "Borne basse", "Borne haute", "Un an avant"],
        f.map((a) => [
          a.date.slice(0, 7),
          fmt(a.value),
          fmt(a.lo),
          fmt(a.hi),
          fmt(a.ref),
        ]),
      ) + exp("courbes"),
    ) +
    card(
      "Comparer les méthodes",
      table(
        ["Méthode", "Cumul en hl", "WAPE global", "WAPE en juillet"],
        l.map((a) => [
          a.modele,
          fmt(a.prevu_hl),
          ...["Ensemble", "Juillet"].map((k) =>
            err(r.find((b) => b.modele === a.modele && b.groupe === k).wape),
          ),
        ]),
        state.model,
      ) +
        note(
          "La somme des lissages additionne les projections AOP et IGP. Le lissage sans pic remplace juin et juillet 2020 par leur moyenne des trois années précédentes dans l’apprentissage.",
        ),
    )
  );
}
function testJuillet(cat, h) {
  const a = D.comparaison_juillet.filter(
    (x) => x.serie === cat && x.horizon === h && x.modele === "Lissage additif",
  );
  const gain = sum(a, "gain_hl") / a.length,
    maxi = Math.max(...a.map((q) => Math.abs(q.gain_sans_cette_date_hl)), 1);
  const bars = a
    .map((q) => {
      let v = q.gain_sans_cette_date_hl,
        n = (Math.abs(v) * 49) / maxi;
      return (
        '<div class="gainline"><span>Sans ' +
        q.origine.slice(0, 4) +
        '</span><div class="rail"><i style="left:' +
        (v < 0 ? 50 - n : 50) +
        "%;width:" +
        n +
        "%;background:" +
        (v < 0 ? V : T) +
        '"></i></div><strong style="color:' +
        (v < 0 ? V : T) +
        '">' +
        sg(v) +
        " hl</strong></div>"
      );
    })
    .join("");
  const n = a.filter(
    (x) => Math.sign(x.gain_sans_cette_date_hl) !== Math.sign(gain),
  ).length;
  return card(
    "Le classement tient-il si l’on retire un départ de juillet ?",
    note(
      cat +
        " · " +
        h +
        " mois · cinq départs de juillet. Un gain positif indique que le lissage additif réduit l’erreur absolue par rapport à la reconduction saisonnière.",
    ) +
      '<div class="resume">Gain moyen sur les cinq dates <b>' +
      sg(gain) +
      " hl</b>. Le classement s’inverse <b>" +
      n +
      " fois sur 5</b> quand on retire une date à la fois.</div>" +
      bars +
      note(
        "Chaque barre représente le gain moyen en hl sur les quatre dates restantes. À gauche du zéro, la reconduction est plus précise. À droite, le lissage est plus précis. Les modèles restent inchangés.",
      ) +
      "<details><summary>Voir les volumes par départ en hl</summary>" +
      table(
        ["Juillet", "Réalisé", "Reconduction", "Lissage", "Gain"],
        a.map((z) => [
          z.origine.slice(0, 4),
          fmt(z.observe_hl),
          fmt(z.naif_hl),
          fmt(z.prevu_hl),
          sg(z.gain_hl),
        ]),
      ) +
      "</details>" +
      exp("comparaison_juillet"),
  );
}
function validation() {
  let cat = state.zone2,
    h = +state.h,
    r = D.performance
      .filter(
        (z) => z.serie == cat && z.horizon == h && z.groupe == state.period,
      )
      .sort((a, b) => a.mae - b.mae);
  let e = D.erreurs.filter((z) => z.serie == cat && z.horizon == h),
    c = D.comparaison.filter(
      (z) => z.serie === cat && z.horizon === h && z.retard === h - 1,
    ),
    sh = D.ruptures.filter((z) => z.serie == cat && z.nb_sauts === 2);
  let b = D.corrections.filter((z) => z.serie === cat && z.horizon === h);
  let labels = {
    brut: "Aucune",
    moyenne: "Moyenne passée",
    mediane: "Médiane passée",
    mobile12: "12 dernières erreurs",
  };
  let m = Math.max(...e.map((z) => Math.abs(z.erreur_hl)));
  let g =
    '<div style="display:flex;align-items:center;height:180px;gap:2px;background:linear-gradient(transparent 49.7%,#676c69 50%,transparent 50.3%)">' +
    e
      .map(
        (z) =>
          '<span style="flex:1;background:' +
          (z.erreur_hl > 0 ? V : T) +
          ";height:" +
          (Math.abs(z.erreur_hl) / m) * 48 +
          "%;transform:translateY(" +
          (z.erreur_hl > 0 ? "-" : "") +
          '50%)" data-label="' +
          z.origine +
          " · " +
          sg(z.erreur_hl) +
          ' hl"></span>',
      )
      .join("") +
    "</div>";
  return (
    heading(
      "08   /   Validation chronologique",
      "Fiabilité des prévisions",
      sel("zone2", "Série", ["Total", "AOP", "IGP"]) +
        sel("h", "Mois", ["6", "12"]) +
        sel(
          "period",
          "Groupe du classement",
          u(D.performance.map((z) => z.groupe)),
        ),
    ) +
    card(
      "Classement · " + r[0].n + " dates par méthode",
      table(
        ["Modèle", "MAE en hl", "Biais en hl", "WAPE", "Surestimations"],
        r.map((z) => [
          z.modele,
          fmt(z.mae),
          sg(z.biais),
          err(z.wape),
          z.surestimations,
        ]),
      ) +
        note(
          "Le WAPE rapporte la somme des écarts absolus sur les cumuls au volume observé. Un biais positif indique une surestimation. Le groupe agit sur ce classement seul. Les dates sans chevauchement commencent en juillet 2021.",
        ) +
        exp("performance"),
    ) +
    testJuillet(cat, h) +
    card(
      "Erreurs du lissage additif · toutes dates",
      g +
        '<div class="top">' +
        e[0].origine +
        "<span>± " +
        hl(m) +
        "</span>" +
        e.at(-1).origine +
        "</div>" +
        note(
          "Une barre par départ. Le bordeaux indique une surestimation. Les fenêtres se chevauchent.",
        ),
    ) +
    card(
      "Faut-il corriger le biais du lissage additif ?",
      table(
        [
          "Correction",
          "MAE globale · " + b[0].n + " dates",
          "MAE juillet · " + b.at(-1).n + " dates",
        ],
        b
          .filter((z) => z.groupe == "Ensemble")
          .map((z) => [
            labels[z.methode],
            hl(z.mae),
            hl(
              b.find((y) => y.groupe == "Juillet" && y.methode == z.methode)
                .mae,
            ),
          ]),
      ) +
        note(
          "Un minimum de douze erreurs arrivées à échéance est requis. Ces tests portent sur un sous-ensemble des départs.",
        ),
    ) +
    card(
      "Comparaison au naïf · toutes dates",
      table(
        [
          "Méthode",
          "Gain moyen en hl",
          "p HAC",
          "p DM ajusté",
          "Bootstrap 95 % en hl",
        ],
        c.map((z) => [
          z.modele,
          sg(z.gain_hl),
          fmt(z.p_hac, 3),
          fmt(z.p_hln, 3),
          fmt(z.bloc_h_bas) + " à " + fmt(z.bloc_h_haut),
        ]),
      ) +
        note(
          "Écarts de pertes absolues. Test bilatéral ajusté pour petit échantillon, retard h − 1. Rééchantillonnage circulaire par blocs de h mois. Résultats exploratoires, sensibles aux hypothèses.",
        ) +
        exp("comparaison"),
    ) +
    card(
      "Changements de niveau · deux ruptures possibles",
      table(
        ["Série", "Première date", "Seconde date", "Second saut en hl/mois"],
        sh.map((z) => [z.traitement, z.date1, z.date2, sg(z.saut2_hl)]),
      ) +
        note(
          "Régression à effets mensuels, segments de 24 mois au minimum. Les dates sont estimées sur la série complète. Elles ne permettent pas d’attribuer une cause.",
        ),
    )
  );
}
function seuils(r) {
  const a = D.seuils.filter((z) => z.offre === state.offre),
    c = a.find((x) => x.scenario === state.choix);
  return card(
    "À partir de quel écart le stock augmente-t-il ?",
    '<div class="resume">Pour le rythme sélectionné et une production de ' +
      hl(c.production_hl) +
      ", le stock augmente si l’écart dépasse <b>" +
      sg(c.ecart_critique_hl) +
      " hl</b>. Ce seuil est égal aux sorties moins la production IG.</div>" +
      table(
        [
          "Sorties",
          "Stock bas",
          "Stock médian",
          "Stock haut",
          "Test à écart nul",
        ],
        a.map((z) => [
          z.scenario,
          fmt(z.min_solde_hl),
          fmt(z.med_solde_hl),
          fmt(z.max_solde_hl),
          fmt(z.solde_si_zero_hl),
        ]),
        state.choix,
      ) +
      note(
        "Solde en hl. Les trois premières estimations utilisent les écarts comptables observés de 2023-2024 à 2025-2026. La dernière suppose un écart nul, hors des trois observations. Ce tableau compare les quatre écarts pour la production choisie.",
      ) +
      exp("seuils"),
  );
}
function prospective() {
  let g = D.grille.filter(
      (z) => z.offre == state.offre && z.ajustement == state.res,
    ),
    r = g.find((z) => z.scenario === state.choix);
  return (
    heading(
      "09   /   Simulation conditionnelle · campagne 2026-2027",
      "Quelle pression sur les stocks ?",
      sel("offre", "Volume IG estimé", ["Bas", "Médian", "Haut"]) +
        sel("res", "Écart comptable", ["Médian", "Zéro", "Min", "Max"]) +
        sel(
          "choix",
          "Scénario",
          g.map((z) => z.scenario),
        ),
    ) +
    kpis([
      [
        "Production IG simulée",
        small(r.production_hl),
        "Sur 8 M hl toutes catégories",
      ],
      [
        "Sorties envisagées",
        small(r.sorties_hl),
        pct(r.variation_pct) + " sur la dernière campagne",
      ],
      [
        "Solde simulé",
        small(r.solde_hl),
        sg(r.ecart_hl) + " hl face au stock initial",
      ],
    ]) +
    ins(
      "<b>Les 27 combinaisons utilisant les écarts passés donnent une hausse du stock.</b> Le réglage Zéro sert à tester une rupture avec les trois derniers bilans. Ces cas ne sont pas des probabilités. Le seuil de sorties pour stabiliser le stock avec les réglages actuels est de " +
        hl(r.seuil_hl) +
        " (" +
        pct(100 * (r.seuil_hl / 7488948 - 1)) +
        " sur un an).",
    ) +
    seuils(r) +
    card(
      "Trois rythmes de sortie",
      table(
        [
          "Hypothèse",
          "Évolution",
          "Sorties en hl",
          "Solde en hl",
          "Variation du stock en hl",
        ],
        g.map((z) => [
          z.scenario,
          pct(z.variation_pct),
          fmt(z.sorties_hl),
          fmt(z.solde_hl),
          sg(z.ecart_hl),
        ]),
        state.choix,
      ) +
        note(
          "Les scénarios de recul et de reprise utilisent les quantiles 10 % et 90 % des neuf évolutions annuelles des sorties. Le scénario intermédiaire reconduit les volumes 2025-2026. Aucune probabilité attribuée.",
        ) +
        exp("grille"),
    ) +
    grid(
      card(
        "Calcul du solde",
        table(
          ["Composante", "Hectolitres"],
          [
            ["Stock au 31 juillet 2026", fmt(r.debut_hl)],
            ["Production AOP et IGP", sg(r.production_hl)],
            ["Écart de rapprochement", sg(r.residuel_hl)],
            ["Sorties", sg(-r.sorties_hl)],
            ["Solde indicatif", fmt(r.solde_hl)],
          ],
        ) +
          note(
            "Le seuil de stabilité correspondant est de " +
              hl(r.seuil_hl) +
              " de sorties.",
          ),
      ),
      card(
        "À vérifier avant la prochaine décision",
        note(
          "L’estimation de la DRAAF concerne toutes les catégories. Les parts AOP et IGP historiques de chaque département donnent trois hypothèses de production.",
        ) +
          note(
            "L’écart comptable réunit les mouvements non décrits par les sources. Les trois derniers écarts vont de 0,90 à 1,25 million d’hl. Vérifier les transferts, les reclassements et les contrats restant à livrer avant de conclure.",
          ),
      ),
    ) +
    card(
      "Le choix du modèle change-t-il le diagnostic ?",
      note(
        "Avec la production et l’écart sélectionnés, chaque ligne remplace les sorties du scénario par la projection annuelle de la méthode. Il s’agit du total AOP et IGP des deux départements. Les méthodes partagent le même historique.",
      ) +
        table(
          [
            "Modèle",
            "Sorties en hl",
            "Stock simulé en hl",
            "Variation du stock en hl",
          ],
          D.reperes
            .filter((m) => m.serie === "Total" && m.horizon === 12)
            .map((m) => [
              m.modele,
              fmt(m.prevu_hl),
              fmt(r.debut_hl + r.seuil_hl - m.prevu_hl),
              sg(r.seuil_hl - m.prevu_hl),
            ]),
        ),
    ) +
    card(
      "D’où vient l’écart entre les stocks et les flux ?",
      table(
        [
          "Campagne",
          "Catégorie",
          "Stock initial",
          "Production",
          "Sorties",
          "Stock final",
          "Écart",
        ],
        D.pont_categories.map((z) => [
          z.annee + "–" + String(z.annee + 1).slice(2),
          z.categorie,
          ...[
            z.debut_hl,
            z.production_hl,
            z.sorties_hl,
            z.fin_hl,
            z.residuel_hl,
          ].map((x) => fmt(x)),
        ]),
      ) +
        note(
          "Écart en hl = stock final − stock initial − production + sorties. Les déclarants et les opérations couvertes diffèrent. Les calculs précèdent les arrondis. En 2025-2026, 71 % de cet écart concerne les IGP.",
        ) +
        exp("pont_categories"),
    ) +
    card(
      "Faire varier les sorties autour de 2025-2026",
      '<div class="top"><output id="rate"></output><b id="solde"></b></div><input id="slider" type="range" min="-15" max="15" step="0.5" value="' +
        state.shock +
        '" aria-label="Variation libre des sorties"><div class="top"><span>−15 %</span><span>+15 %</span></div>' +
        note(
          "Essai indépendant des trois lignes du tableau, à offre et écart comptable sélectionnés.",
        ),
    )
  );
}
function bindSlider() {
  let slider = $("slider");
  slider.oninput = () => {
    state.shock = +slider.value;
    let q = D.grille.find(
      (z) =>
        z.offre == state.offre &&
        z.ajustement == state.res &&
        z.scenario === "Rythme inchangé",
    );
    $("rate").textContent = pct(state.shock) + " de sorties";
    $("solde").textContent =
      "Solde de " + hl(q.solde_hl - (q.sorties_hl * state.shock) / 100);
  };
  slider.oninput();
}
