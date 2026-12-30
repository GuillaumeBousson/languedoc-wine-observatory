const $ = (s) => document.getElementById(s),
  V = "#77213e",
  T = "#14695d",
  G = "#b47a2c";
const fmt = (x, n = 0) =>
    x == null
      ? "—"
      : Number(x).toLocaleString("fr-FR", {
          maximumFractionDigits: n,
          minimumFractionDigits: n,
        }),
  sg = (x, n = 0) => (x == null ? "—" : (x > 0 ? "+" : "") + fmt(x, n)),
  pct = (x) => (x == null ? "—" : sg(x, 2) + " %"),
  sum = (a, k) => a.reduce((s, z) => s + z[k], 0),
  hl = (x) => fmt(x) + " hl",
  u = (x) => [...new Set(x)],
  yrs = D.bilan_11_34.map((z) => z.campagne),
  ms = [
    "Août",
    "Sept.",
    "Oct.",
    "Nov.",
    "Déc.",
    "Janv.",
    "Févr.",
    "Mars",
    "Avr.",
    "Mai",
    "Juin",
    "Juil.",
  ];
const tabs = [
  "Bilan",
  "Marchés",
  "Produits",
  "Stocks",
  "Fin 2026",
  "Campagne",
  "Année 2027",
  "Fiabilité",
  "Scénarios",
  "Qualité",
];
// Une URL par vue. Les filtres restent locaux à la session.
const vues = [
  "bilan",
  "marches",
  "produits",
  "stocks",
  "fin-2026",
  "campagne",
  "annee-2027",
  "fiabilite",
  "scenarios",
  "qualite",
];
function vueDemandee() {
  return Math.max(0, vues.indexOf(location.hash.slice(1)));
}
function ouvrirVue(i) {
  const cible = "#" + vues[i];
  if (location.hash !== cible) location.hash = cible;
  changerVue();
}
function changerVue() {
  const navigationActive = $("tabs").contains(document.activeElement);
  state.page = vueDemandee();
  render();
  if (navigationActive)
    $("tabs").querySelector("button.on").focus({ preventScroll: true });
  window.scrollTo(0, 0);
}
window.addEventListener("hashchange", () => {
  if (state.page !== vueDemandee()) changerVue();
});
let state = {
  page: vueDemandee(),
  serieAn: "Total",
  modeleAn: "Lissage additif",
  year: yrs.at(-1),
  zone: "Ensemble",
  stock: "2026",
  cat: "Ensemble",
  model: "Lissage additif",
  h: "12",
  period: "Ensemble",
  zone2: "Total",
  produit: "Faugères",
  offre: "Médian",
  res: "Médian",
  choix: "Rythme inchangé",
  segment: "Aude · IGP",
  shock: -5,
  anom: "Mars 2024",
};
$("land").innerHTML = Array.from(
  { length: 26 },
  (_, i) =>
    '<path d="M 75 ' +
    (280 - i * 4) +
    " Q 310 " +
    (78 - i * 4) +
    " 450 " +
    (150 - i * 3) +
    " T 750 " +
    (45 - i * 9) +
    '" stroke="#f6cbaa" stroke-width="1.5" fill="none"/>',
).join("");
const sel = (k, name, list) =>
  "<label>" +
  name +
  '<select id="' +
  k +
  '" onchange="state[this.id]=this.value;const field=this.id;render();$(field).focus({preventScroll:true})">' +
  list
    .map(
      (x) =>
        "<option " + (x == state[k] ? "selected" : "") + ">" + x + "</option>",
    )
    .join("") +
  "</select></label>";
const heading = (label, name, filters = "") =>
  '<div class="top"><div><div class="tag">' +
  label +
  "</div><h2>" +
  name +
  '</h2></div><div class="tools">' +
  filters +
  "</div></div>";
const card = (title, s) =>
    '<div class="card"><h3>' + title + "</h3>" + s + "</div>",
  grid = (s, t, e = false) =>
    '<div class="grid ' + (e ? "equal" : "") + '">' + s + t + "</div>",
  note = (s) => '<p class="note">' + s + "</p>",
  ins = (s) => '<div class="insight">' + s + "</div>",
  kpis = (a) =>
    '<div class="kpis">' +
    a
      .map(
        ([name, v, s]) =>
          '<div><span class="micro">' +
          name +
          "</span><strong>" +
          v +
          '</strong><span class="note">' +
          s +
          "</span></div>",
      )
      .join("") +
    "</div>";
function table(labels, rows, focus = "") {
  return (
    '<div class="scroll" tabindex="0"><table><thead><tr>' +
    labels.map((v) => "<th>" + v + "</th>").join("") +
    "</tr></thead><tbody>" +
    rows
      .map(
        (r) =>
          '<tr class="' +
          (r[0] === focus ? "focus" : "") +
          '">' +
          r.map((v) => "<td>" + v + "</td>").join("") +
          "</tr>",
      )
      .join("") +
    "</tbody></table></div>"
  );
}
function plot(labels, sets) {
  let w = innerWidth < 660 ? 365 : 570,
    h = 232,
    vals = sets.flatMap((s) => s[2]).filter((x) => x != null),
    min = Math.floor((Math.min(...vals) * 0.92) / 10000) * 10,
    max = Math.ceil((Math.max(...vals) * 1.055) / 10000) * 10;
  let x = (i) => 48 + (i * (w - 68)) / (labels.length - 1),
    y = (v) => h - 28 - ((v / 1000 - min) / (max - min)) * (h - 49);
  let g =
    '<svg role="img" aria-label="Évolution en milliers d’hectolitres" class="chart" viewBox="0 0 ' +
    w +
    " " +
    h +
    '">';
  for (let j = 0; j <= 4; j++) {
    let v = min + ((max - min) * j) / 4,
      z = y(v * 1000);
    g +=
      '<path d="M45 ' +
      z +
      " H" +
      (w - 16) +
      '" stroke="#e4e6e3"/><text x="39" text-anchor="end" y="' +
      (z + 4) +
      '" font-size="11">' +
      fmt(v) +
      "</text>";
  }
  labels.forEach((v, i) => {
    if (w > 400 || i % 2 === 0 || labels.length < 6)
      g +=
        '<text x="' +
        x(i) +
        '" y="' +
        (h - 5) +
        '" text-anchor="middle" font-size="11">' +
        v +
        "</text>";
  });
  for (let [name, color, vs] of sets) {
    g +=
      '<polyline stroke="' +
      color +
      '" stroke-width="2.7" fill="none" points="' +
      vs.map((v, i) => (v == null ? "" : x(i) + "," + y(v))).join(" ") +
      '"/>';
    vs.forEach((v, i) => {
      if (v != null)
        g +=
          '<circle data-label="' +
          name +
          " · " +
          labels[i] +
          " · " +
          hl(v) +
          '" cx="' +
          x(i) +
          '" cy="' +
          y(v) +
          '" r="4.3" stroke="white" stroke-width="1.4" fill="' +
          color +
          '"/>';
    });
  }
  return (
    '<div class="unit">Milliers d’hectolitres</div>' +
    g +
    '</svg><div class="leg">' +
    sets.map((s) => '<b style="--cl:' + s[1] + '">' + s[0] + "</b>").join("") +
    "</div>"
  );
}
const bars = (items) =>
  items
    .map(
      ([a, v, col, show]) =>
        '<div class="row"><span>' +
        a +
        "</span><b>" +
        (show || hl(v)) +
        '</b></div><div class="bar"><i style="background:' +
        col +
        ";width:" +
        (Math.abs(v) / Math.max(1, ...items.map((i) => Math.abs(i[1])))) * 100 +
        '%"></i></div>',
    )
    .join("");
const exp = (k) =>
  '<button class="dl" onclick="downloadCsv(\'' +
  k +
  "')\">Exporter la table complète · CSV</button>";
function downloadCsv(k) {
  const a = D[k];
  const csv = [Object.keys(a[0]), ...a.map((r) => Object.values(r))]
    .map((r) =>
      r
        .map(
          (x) =>
            '"' +
            (typeof x === "number"
              ? String(x).replace(".", ",")
              : String(x ?? "")
            ).replaceAll('"', '""') +
            '"',
        )
        .join(";"),
    )
    .join("\n");
  let el = document.createElement("a");
  el.href = URL.createObjectURL(
    new Blob(["\ufeff" + csv], { type: "text/csv" }),
  );
  el.download = k + ".csv";
  el.click();
  setTimeout(() => URL.revokeObjectURL(el.href), 5000);
}
function bilan() {
  let all = D.contributions.filter(
      (z) => state.zone == "Ensemble" || state.zone == z.departement,
    ),
    r = all.filter((z) => z.campagne == state.year),
    v = sum(r, "volume_hl"),
    a = sum(r, "precedent_hl"),
    e = v - a,
    idx = yrs.indexOf(state.year),
    g = yrs.map((t) =>
      sum(
        all.filter((z) => z.campagne == t),
        "volume_hl",
      ),
    ),
    segs = r.map((z) => [
      z.departement + " · " + z.categorie,
      z.ecart_hl,
      z.ecart_hl < 0 ? V : T,
      sg(z.ecart_hl) + " hl",
    ]);
  return (
    heading(
      "01   /   Aude et Hérault",
      "Bilan de campagne",
      sel("year", "Campagne", yrs.slice().reverse()) +
        sel("zone", "Territoire", ["Ensemble", "Aude", "Hérault"]),
    ) +
    kpis([
      ["Sorties AOP + IGP", hl(v), state.year + " · août à juillet"],
      [
        "Variation annuelle",
        a ? pct((100 * e) / a) : "—",
        a ? sg(e) + " hl sur un an" : "Première campagne disponible",
      ],
      [
        "Part des IGP",
        fmt(
          (100 *
            sum(
              r.filter((z) => z.categorie == "IGP"),
              "volume_hl",
            )) /
            v,
          1,
        ) + " %",
        "Du volume de la sélection",
      ],
    ]) +
    grid(
      card(
        "Dix campagnes de sorties",
        plot(
          yrs.map((y) => y.slice(2, 4) + "/" + y.slice(-2)),
          [[state.zone, V, g]],
        ) +
          note(
            "Les courbes couvrent tout l’historique du territoire sélectionné.",
          ),
      ),
      card(
        "Écart par segment",
        note("Variation par rapport à la campagne précédente · " + state.year) +
          (a ? bars(segs) : "Aucune année de comparaison disponible."),
      ),
    ) +
    (state.year === yrs.at(-1) && state.zone == "Ensemble"
      ? ins(
          "<b>Le recul se concentre dans l’Aude.</b> Ses sorties baissent de 186 674 hl. La progression de 31 075 hl dans l’Hérault compense une partie de ce recul. Le total inclut plusieurs interprofessions. La vue Produits permet de vérifier le détail de cinq dénominations du CIVL.",
        )
      : "") +
    (["2023-2024", "2024-2025"].includes(state.year)
      ? ins(
          "Mars 2024 affecte le détail des catégories ou la comparaison annuelle. Voir la page Qualité.",
        )
      : "") +
    card(
      "Répartition mensuelle",
      plot(ms, [
        [
          state.year,
          T,
          D.mensuel
            .filter((z) => z.campagne == state.year)
            .map((z) => sum(allMonthly(z.date), "ig_mois_hl")),
        ],
        ...(idx
          ? [
              [
                yrs[idx - 1],
                G,
                D.mensuel
                  .filter((z) => z.campagne == yrs[idx - 1])
                  .map((z) => sum(allMonthly(z.date), "ig_mois_hl")),
              ],
            ]
          : []),
      ]) +
        note(
          "Le graphique suit le territoire choisi. L’export contient les quatre départements avec leur indicateur de périmètre.",
        ) +
        exp("flux_ig"),
    ) +
    card(
      "Comparaison territoriale · " + state.year,
      table(
        [
          "Département",
          "Périmètre",
          "Sorties en hl",
          "Sur un an",
          "Indice 2016-2017 = 100",
        ],
        D.geographie
          .filter((z) => z.campagne === state.year)
          .map((z) => [
            z.departement,
            [11, 34].includes(+z.code_dept) ? "Principal" : "Comparaison",
            fmt(z.volume_hl),
            z.variation_pct == null ? "—" : pct(z.variation_pct),
            fmt(z.base100, 1),
          ]),
      ) +
        note(
          "Les quatre départements sont affichés quelle que soit la zone sélectionnée. Le Gard et les Pyrénées-Orientales servent à comparer les tendances locales. Ils restent exclus de la prévision.",
        ) +
        exp("geographie"),
    )
  );
}
function allMonthly(date) {
  return D.flux_ig.filter(
    (z) =>
      z.date == date &&
      z.perimetre == "Principal" &&
      (state.zone == "Ensemble" || state.zone == z.departement),
  );
}
function recolte() {
  const p = D.production.filter(
    (z) =>
      [11, 34].includes(+z.code_dept) &&
      (state.cat === "Ensemble" || state.cat === z.categorie),
  );
  return card(
    "Récoltes antérieures à l’inventaire · " + state.cat,
    table(
      ["Récolte", "Aude en hl", "Hérault en hl", "Total en hl"],
      [2023, 2024, 2025]
        .filter((y) => y < +state.stock)
        .map((y) => {
          let rows = p.filter((z) => z.annee == y);
          return [
            y,
            ...[11, 34].map((d) =>
              fmt(
                sum(
                  rows.filter((z) => z.code_dept == d),
                  "production_hl",
                ),
              ),
            ),
            fmt(sum(rows, "production_hl")),
          ];
        }),
    ) +
      note(
        "Production hors rubrique VSI / VCI. Pour le stock de juillet, on retient les récoltes des années précédentes disponibles depuis 2023. Les transferts et les reclassements empêchent de déduire le stock final des seules récoltes et sorties.",
      ) +
      exp("production"),
  );
}
function stocks() {
  let ys = ["2023", "2024", "2025", "2026"],
    rows = D.disponibilites.filter(
      (z) => state.cat == "Ensemble" || z.categorie == state.cat,
    ),
    vol = (y) =>
      sum(
        rows.filter((z) => z.date_stock.startsWith(y)),
        "stock_hl",
      ),
    current = vol(state.stock),
    prev = vol(String(+state.stock - 1)),
    base = sum(
      D.contributions.filter(
        (z) =>
          z.campagne.endsWith(state.stock) &&
          (z.categorie == state.cat || state.cat == "Ensemble"),
      ),
      "volume_hl",
    ),
    colors = ["Rouge", "Blanc", "Rosé"],
    pal = [V, G, "#cd6e7c"],
    fg = D.faugeres.filter((z) => z.date_stock.startsWith(state.stock));
  return (
    heading(
      "04   /   Disponibilités",
      "Stocks à la production",
      sel("stock", "Inventaire au 31 juillet", ys.slice().reverse()) +
        sel("cat", "Catégorie", ["Ensemble", "AOP", "IGP"]),
    ) +
    kpis([
      ["Inventaire", hl(current), "Aude et Hérault"],
      [
        "Sur un an",
        prev ? pct(100 * (current / prev - 1)) : "—",
        "À date d’inventaire identique",
      ],
      [
        "Couverture indicative",
        fmt((12 * current) / base, 2) + " mois",
        "Au rythme des sorties passées",
      ],
    ]) +
    grid(
      card("Quatre inventaires", plot(ys, [[state.cat, T, ys.map(vol)]])),
      card(
        "Stocks par couleur · " + state.stock,
        bars(
          colors.map((a, i) => [
            a,
            sum(
              rows.filter(
                (z) => z.couleur == a && z.date_stock.startsWith(state.stock),
              ),
              "stock_hl",
            ),
            pal[i],
          ]),
        ) + exp("disponibilites"),
      ),
    ) +
    ins(
      "La couverture rapporte le stock au rythme moyen des douze derniers mois. Une nouvelle récolte, des transferts ou des changements de catégorie peuvent modifier ce rythme." +
        (state.cat !== "Ensemble" && state.stock === "2024"
          ? " Le détail AOP et IGP des sorties de mars 2024 repose sur la ventilation décrite dans la vue Qualité."
          : ""),
    ) +
    (+state.stock > 2023 ? recolte() : "") +
    card(
      "Faugères · stocks de trois vins AOP",
      note(
        "La date suit la sélection. Cette fiche reste limitée aux trois produits AOP même si le filtre supérieur affiche les IGP.",
      ) +
        table(
          ["Produit", "Code", "Stock au 31 juillet " + state.stock],
          fg.map((z) => [
            z.libelle,
            z.code_produit,
            fmt(z.stock_hl, 2) + " hl",
          ]),
        ) +
        note("Ces stocks ne doivent pas être ajoutés au total départemental."),
    )
  );
}

function quality() {
  let mar = state.anom == "Mars 2024",
    a = D.alertes.filter((z) => z.date.startsWith(mar ? "2024" : "2025"));
  return (
    heading(
      "10   /   Traçabilité",
      "Vérification des déclarations",
      sel("anom", "Anomalie", ["Mars 2024", "Mai 2025"]),
    ) +
    kpis([
      ["Écarts numériques", "8 lignes", "Deux mois · quatre départements"],
      ["Série principale", "120 mois", "Dix campagnes complètes"],
      ["Formats sources", "21 fichiers DGDDI", "Et cinq tables de contexte"],
    ]) +
    card(
      "État 161 A · " + state.anom,
      table(
        [
          "Département",
          "Ligne",
          "AOP publiées",
          "IGP publiées",
          "IGP implicites¹",
          "Flux IG",
          "Écart total²",
        ],
        a.map((z) => [
          z.departement,
          z.ligne,
          fmt(z.aop),
          fmt(z.igp),
          fmt(z.igp_implicite_hl),
          fmt(z.ig_mois_hl),
          sg(z.ecart_total_hl),
        ]),
      ) +
        note(
          "¹ Cumul IG moins antérieurs moins AOP. ² Somme des postes moins total publié. Tous les volumes sont en hl.",
        ) +
        exp("alertes"),
    ) +
    ins(
      mar
        ? "<b>En mars 2024, la colonne IGP paraît décalée d’une ligne.</b> Sur les deux départements principaux, l’écart de 678 916 hl fait passer la variation annuelle 2023-2024 de −7,15 % sur les colonnes brutes à +0,88 % sur les cumuls. La ventilation implicite suppose que les AOP sont exactes."
        : "<b>En mai 2025, les deux catégories concordent avec les cumuls IG.</b> Le rapprochement avec le total toutes catégories échoue. Le calcul principal est conservé.",
    ) +
    card(
      mar
        ? "95 correspondances sur 95 lignes comparables"
        : "96 valeurs identiques à celles du mois précédent",
      note(
        mar
          ? "Sur les lignes 25 à 119 de l’état national, le volume IGP reconstitué correspond toujours à la cellule de la ligne précédente en colonne C. Sur ces 95 valeurs, 66 sont non nulles. La première ligne ne possède pas de département précédent."
          : "Pour les vins sans IG, les 96 valeurs de mai sont identiques à celles d’avril. Elles diffèrent dans 86 cas du flux de mai obtenu par les cumuls. Sur chacune des 96 lignes, la somme AOP et IGP correspond aux cumuls IG.",
      ) +
        table(
          mar
            ? [
                "Département",
                "Ligne",
                "IGP publiée",
                "IGP reconstituée",
                "IGP ligne précédente",
              ]
            : [
                "Département",
                "Ligne",
                "Avril sans IG",
                "Mai sans IG",
                "Mai par différence",
              ],
          D.controle_national
            .filter((x) => a.some((v) => v.ligne === x.ligne))
            .map((x) => [
              x.departement,
              x.ligne,
              ...(mar
                ? [
                    x.igp_mars_publie_hl,
                    x.igp_mars_implicite_hl,
                    x.igp_ligne_precedente_hl,
                  ]
                : [
                    x.sans_ig_avril_publie_hl,
                    x.sans_ig_mai_publie_hl,
                    x.sans_ig_mai_implicite_hl,
                  ]
              ).map((q) => fmt(q)),
            ]),
        ) +
        note(
          "Les quatre lignes du périmètre élargi sont présentées ici en hl. Les 96 lignes nationales sont disponibles dans l’export. La DGDDI reste la seule source habilitée à confirmer une rectification.",
        ) +
        exp("controle_national"),
    ) +
    card(
      "Règles de lecture",
      note(
        "Le flux IG est la différence entre le cumul et les antérieurs. Les feuilles communes d’août utilisent la somme des deux catégories. Les raccords et le cumul final de juillet sont vérifiés dans chaque département. En juin 2018, le titre interne indique mai mais le nom de feuille et les cumuls confirment juin.",
      ) +
        note(
          "La première campagne retenue débute en août 2016, après l’inclusion des négociants vinificateurs en mai 2016. La reconstitution des IGP reste une hypothèse de travail indépendante.",
        ),
    ) +
    card(
      "Sources et champs",
      table(
        ["Référence", "Producteur", "Date", "Document"],
        D.references.map((a) => [
          a.id,
          a.organisme,
          a.edition,
          '<a href="' +
            a.url +
            '" target="_blank" rel="noopener">' +
            a.localisation +
            "</a>",
        ]),
      ),
    )
  );
}
function render() {
  document.title = tabs[state.page] + " · Observatoire viticole du Languedoc";
  $("tip").hidden = true;
  $("tabs").innerHTML = tabs
    .map(
      (s, i) =>
        '<button aria-pressed="' +
        (i === state.page) +
        '" class="' +
        (i === state.page ? "on" : "") +
        '" onclick="ouvrirVue(' +
        i +
        ')">' +
        s +
        "</button>",
    )
    .join("");
  $("app").innerHTML = [
    bilan,
    market,
    product,
    stocks,
    decembre,
    forecast,
    civil,
    validation,
    prospective,
    quality,
  ][state.page]();
  if (state.page === 8) bindSlider();
}
document.addEventListener("pointermove", (e) => {
  let v = e.target.dataset.label,
    t = $("tip");
  t.hidden = !v;
  if (v) {
    t.textContent = v;
    t.style.left =
      Math.max(2, Math.min(innerWidth - t.offsetWidth - 5, e.clientX + 10)) +
      "px";
    t.style.top = e.clientY - 45 + "px";
  }
});
