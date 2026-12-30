const months = [
  "Janv.",
  "Févr.",
  "Mars",
  "Avr.",
  "Mai",
  "Juin",
  "Juil.",
  "Août",
  "Sept.",
  "Oct.",
  "Nov.",
  "Déc.",
];
const etsName = "Lissage additif",
  naiveName = "Naïf saisonnier";
function decembre() {
  const base = D.perspectives_annuelles.find(
    (z) => z.serie === "Total" && z.modele === etsName,
  );
  const proxy = D.test_conjoncture.filter((z) => z.serie === "Total"),
    last = proxy.at(-1),
    past = proxy.filter((z) => z.observe_hl != null);
  const sept = D.bassin_evolution.at(-1),
    prior = D.bassin_evolution.at(-2);
  const a = D.scores_calendrier.filter(
    (z) =>
      z.serie === "Total" &&
      z.groupe === "Juillet" &&
      z.periode === "Août à décembre N",
  );
  const r = D.mois_civils.filter(
    (z) => z.serie === "Total" && z.modele === etsName && z.mois > 7,
  );
  const mean = (k) =>
    past.reduce((s, z) => s + Math.abs(z[k]), 0) / past.length;
  return (
    heading(
      "05   /   Point au 30 décembre 2026",
      "Que sait-on de la fin de 2026 ?",
    ) +
    kpis([
      [
        "Janvier à juillet",
        small(base.jan_juil_2026_hl),
        "Sept mois observés · Douanes",
      ],
      [
        "Août à décembre",
        small(base.fin_2026_hl),
        "Cinq mois estimés · lissage",
      ],
      [
        "Année 2026",
        small(base.annee_2026_estimee_hl),
        "Total provisoire calculé pour l’étude",
      ],
    ]) +
    ins(
      "<b>Le dernier relevé départemental s’arrête en juillet.</b> Pour les cinq mois suivants, la reconduction donne " +
        hl(last.reconduction_hl) +
        " et le lissage " +
        hl(last.lissage_hl) +
        ". Les données de marché publiées à l’automne permettent de tester ces estimations.",
    ) +
    grid(
      card(
        "Les cinq mois à estimer",
        table(
          ["Mois", "2025 observé", "2026 estimé"],
          r.map((z) => [
            months[z.mois - 1],
            hl(z.observe_2025_hl),
            hl(z.estime_2026_hl),
          ]),
        ) +
          note(
            "Le lissage réutilise le profil saisonnier appris jusqu’en juillet. Décembre est encore en cours à la date de l’étude.",
          ),
      ),
      card(
        "Quelle erreur sur cinq mois ?",
        table(
          ["Méthode", "Erreur moyenne¹", "WAPE"],
          a
            .filter((z) =>
              [
                naiveName,
                etsName,
                "Lissage sans pic",
                "Lissage robuste",
              ].includes(z.modele),
            )
            .map((z) => [z.modele, hl(z.mae_hl), err(z.wape_pct)]),
        ) +
          note(
            "¹ Moyenne des erreurs absolues pour août à décembre de 2021 à 2025. Le WAPE rapporte la somme des erreurs absolues à celle des volumes observés.",
          ),
      ),
      true,
    ) +
    card(
      "Le bassin donne une indication, sur un autre territoire",
      table(
        ["Sorties commercialisables", "Sept. 2025", "Sept. 2026", "Sur un an"],
        [
          ["AOC", "aoc"],
          ["IGP", "igp"],
          ["AOC et IGP", "ig"],
        ].map(([n, k]) => [
          n,
          hl(prior[k + "_hl"]),
          hl(sept[k + "_hl"]),
          pct(sept[k + "_pct"]),
        ]),
      ) +
        note(
          "Douze mois glissants à fin septembre, bassin Languedoc-Roussillon. Les sorties excluent notamment la distillation et les lies. Dix mois sur douze précèdent août 2026. La variation de " +
            pct(last.taux_pct) +
            " ne mesure donc pas le début de campagne dans les deux départements.",
        ) +
        exp("bassin_evolution"),
    ) +
    card(
      "Peut-on appliquer le taux du bassin à l’Aude et à l’Hérault ?",
      table(
        [
          "Août à décembre",
          "Variation du bassin",
          "Même période N−1",
          "Lissage",
          "Taux transposé",
          "Observé",
        ],
        proxy.map((z) => [
          String(z.annee),
          pct(z.taux_pct),
          hl(z.reconduction_hl),
          hl(z.lissage_hl),
          hl(z.transfert_hl),
          z.observe_hl == null ? "Indisponible" : hl(z.observe_hl),
        ]),
      ) +
        note(
          "On applique la variation de septembre aux sorties des cinq mêmes mois de l’année précédente. Les valeurs proviennent toutes de la publication de novembre 2026. La comparaison est rétrospective.",
        ) +
        ins(
          "Sur trois années vérifiables, l’erreur absolue moyenne est de <b>" +
            hl(mean("erreur_transfert_hl")) +
            "</b> avec le taux du bassin, contre " +
            hl(mean("erreur_lissage_hl")) +
            " pour le lissage et " +
            hl(mean("erreur_naif_hl")) +
            " pour la reconduction. La transposition reste un test de sensibilité.",
        ) +
        note(
          "Le vrac IGP offre une seule comparaison complète à la semaine 17. En 2025, la transposition des contrats s’écarte des sorties IGP de 84 235 hl, contre 12 033 hl pour le lissage. Ce test figure dans l’export.",
        ) +
        exp("test_conjoncture"),
    )
  );
}

function yearPlot(rows) {
  const w = innerWidth < 660 ? 340 : 860,
    h = 246,
    start = 41,
    dx = (w - start - 6) / 12,
    bw = dx * 0.34;
  const top =
    Math.ceil(
      Math.max(
        ...rows.flatMap((z) => [
          z.observe_2026_hl ?? z.estime_2026_hl,
          z.prevu_2027_hl,
        ]),
      ) / 80000,
    ) * 80000;
  const y = (v) => h - 32 - (v * (h - 55)) / top;
  let g =
    '<svg viewBox="0 0 ' +
    w +
    " " +
    h +
    '" class="chart2" role="img" aria-label="Comparaison des sorties mensuelles de 2026 et 2027, en milliers d’hectolitres"><defs><pattern id="est" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(35)"><rect width="6" height="6" fill="#faf2de"/><rect width="3" height="6" fill="#a96b17"/></pattern></defs>';
  for (let k = 0; k <= 4; k++) {
    let v = (top * k) / 4;
    g +=
      '<path d="M' +
      start +
      " " +
      y(v) +
      " H" +
      (w - 6) +
      '" stroke="#deded9"/><text x="34" y="' +
      (y(v) + 4) +
      '" text-anchor="end" font-size="11">' +
      fmt(v / 1000) +
      "</text>";
  }
  rows.forEach((z, i) => {
    let x = start + dx * (i + 0.5);
    let label = months[i];
    g +=
      '<text x="' +
      x +
      '" y="' +
      (h - 10) +
      '" text-anchor="middle" font-size="11">' +
      (w < 500 ? label[0] : label) +
      "</text>";
    [z.observe_2026_hl ?? z.estime_2026_hl, z.prevu_2027_hl].forEach((v, j) => {
      const lab =
        label +
        " " +
        (2026 + j) +
        " · " +
        hl(v) +
        " · " +
        (j ? "prévu" : i < 7 ? "observé" : "estimé");
      g +=
        '<rect data-label="' +
        lab +
        '" x="' +
        (x + (j ? 1 : -bw - 1)) +
        '" width="' +
        bw +
        '" y="' +
        y(v) +
        '" height="' +
        (y(0) - y(v)) +
        '" fill="' +
        (j ? T : i < 7 ? V : "url(#est)") +
        '"><title>' +
        lab +
        "</title></rect>";
    });
  });
  return (
    '<div class="unit">Milliers d’hectolitres</div>' +
    g +
    '</svg><div class="leg"><b style="--cl:' +
    V +
    '">2026 observé</b><b style="--cl:' +
    G +
    '">2026 estimé · hachures</b><b style="--cl:' +
    T +
    '">2027 prévu</b></div>'
  );
}

function civil() {
  const s = state.serieAn,
    all = D.perspectives_annuelles.filter((z) => z.serie === s);
  if (!all.some((z) => z.modele === state.modeleAn)) state.modeleAn = etsName;
  const m = state.modeleAn,
    proj = all.find((z) => z.modele === m);
  const filter = (z) => z.serie === s && z.modele === m;
  const mois = D.mois_civils.filter(filter);
  const tests = D.scores_calendrier.filter(
      (z) => z.serie === s && z.periode === "Année civile",
    ),
    july = tests
      .filter((z) => z.groupe === "Juillet")
      .sort((x, y) => x.mae_hl - y.mae_hl),
    glob = tests.find((z) => z.modele === m && z.groupe === "Toutes dates"),
    hist = D.historique_juillet.filter(
      (z) => filter(z) && z.periode === "Année civile" && z.observe_hl != null,
    );
  const end = proj.fin_2027_hl - proj.fin_2026_hl;
  const threshold = proj.annee_2027_hl - proj.jan_juil_2026_hl;
  const why =
    Math.abs(end) < 1
      ? "Le modèle répète le même profil d’août à décembre. L’année et la campagne ont donc le même total par construction."
      : "La prévision d’août à décembre 2027 diffère de celle des cinq derniers mois de 2026 de " +
        sg(end) +
        " hl. C’est tout l’écart entre l’année et la campagne.";
  return (
    heading(
      "07   /   Janvier à décembre 2027",
      "Perspectives pour 2027",
      sel("serieAn", "Série", ["Total", "AOP", "IGP"]) +
        sel(
          "modeleAn",
          "Méthode",
          all.map((z) => z.modele),
        ),
    ) +
    kpis([
      [
        "2026 · estimation",
        hl(proj.annee_2026_estimee_hl),
        "Sept mois observés et cinq estimés",
      ],
      [
        "2027 · prévision",
        hl(proj.annee_2027_hl),
        "Du 6ᵉ au 17ᵉ mois après juillet 2026",
      ],
      [
        "Évolution calculée",
        pct(proj.evolution_estimee_pct),
        "Par rapport à une année encore incomplète",
      ],
    ]) +
    card(
      "Sorties mensuelles · " + s,
      yearPlot(mois) +
        note(
          "Les cinq derniers mois de 2027 appartiennent à la campagne suivante. Le modèle ne connaît pas la récolte 2027.",
        ) +
        "<details><summary>Détail des douze mois en hl</summary>" +
        table(
          ["Mois", "2025 observé", "2026 observé", "2026 estimé", "2027 prévu"],
          mois.map((z) => [
            months[z.mois - 1],
            fmt(z.observe_2025_hl),
            fmt(z.observe_2026_hl),
            fmt(z.estime_2026_hl),
            fmt(z.prevu_2027_hl),
          ]),
        ) +
        exp("mois_civils") +
        "</details>" +
        expliquerCalcul(s, m, 6),
    ) +
    ins("<b>Campagne 2026-2027 · " + hl(proj.campagne_hl) + ".</b> " + why) +
    grid(
      card(
        "Les deux calendriers",
        table(
          ["Période", "Campagne", "Année 2027"],
          [
            ["Août à déc. 2026", hl(proj.fin_2026_hl), "—"],
            [
              "Janv. à juil. 2027",
              hl(proj.jan_juil_2027_hl),
              hl(proj.jan_juil_2027_hl),
            ],
            ["Août à déc. 2027", "—", hl(proj.fin_2027_hl)],
          ],
        ) +
          note(
            "Les sept mois de janvier à juillet figurent dans les deux cumuls. Les additionner compterait deux fois les mêmes volumes.",
          ) +
          exp("perspectives_annuelles"),
      ),
      card(
        "À quel niveau le signe change-t-il ?",
        '<p class="story">' +
          hl(threshold) +
          " d’août à décembre 2026</p>" +
          note(
            "À prévision 2027 fixe, si les cinq mois de 2026 dépassent ce seuil, la comparaison annuelle indique une baisse. En dessous, elle indique une hausse. Ce calcul isole l’effet de la base de comparaison.",
          ) +
          note(
            "L’estimation actuelle pour ces cinq mois est de " +
              hl(proj.fin_2026_hl) +
              ".",
          ),
      ),
      true,
    ) +
    card(
      "La prévision à l’épreuve des quatre années complètes",
      table(
        ["Année", "Prévu", "Observé", "Écart en hl"],
        hist.map((z) => [
          z.fin.slice(0, 4),
          hl(z.prevu_hl),
          hl(z.observe_hl),
          sg(z.erreur_hl),
        ]),
      ) +
        note(
          "Chaque calcul utilise uniquement les données consolidées arrêtées à juillet de l’année précédente. Une erreur positive correspond à une surestimation. Les cinq derniers mois de 2026 restent inconnus.",
        ) +
        table(
          ["Méthode", "2027", "Erreur abs. moyenne", "WAPE", "Biais en hl"],
          july.map((z) => [
            z.modele,
            hl(z.prevu_hl),
            hl(z.mae_hl),
            err(z.wape_pct),
            sg(z.biais_hl),
          ]),
          m,
        ) +
        note(
          "Toutes dates confondues, 44 fenêtres se chevauchent. Les quantiles de leurs erreurs donnent une plage indicative de " +
            hl(glob.bas_hl) +
            " à " +
            hl(glob.haut_hl) +
            ". Seules " +
            glob.n_bandes +
            " fenêtres ont assez de recul pour contrôler cette plage. Aucune probabilité de couverture ne peut en être déduite pour 2027.",
        ) +
        exp("scores_calendrier") +
        exp("perspectives_mensuelles"),
    )
  );
}
