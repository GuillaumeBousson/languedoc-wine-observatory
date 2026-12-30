-- Identifiants des faits. Les deux mesures de sorties ne s'ajoutent jamais.
CREATE UNIQUE INDEX flux_cle ON flux_ig(date,code_dept);
CREATE UNIQUE INDEX detail_cle ON ventilation(date,code_dept,categorie);
CREATE UNIQUE INDEX stock_cle ON stocks_production(date_stock,code_dept,categorie,couleur);
CREATE UNIQUE INDEX prod_cle ON production(annee,code_dept,categorie,couleur);
CREATE UNIQUE INDEX origine_cle ON validation(origine,modele,horizon);
CREATE UNIQUE INDEX mensuel_cle ON trajectoires(origine,modele,pas);

CREATE VIEW mensuel AS
WITH base AS (
 SELECT date,campagne,rang_mois,SUM(ig_mois_hl) AS volume_hl
 FROM flux_ig WHERE perimetre='Principal' GROUP BY date,campagne,rang_mois
)
SELECT *,
 SUM(volume_hl) OVER (PARTITION BY campagne ORDER BY date) AS cumul_hl,
 CASE WHEN ROW_NUMBER() OVER (ORDER BY date)>=12
 THEN SUM(volume_hl) OVER (ORDER BY date ROWS BETWEEN 11 PRECEDING AND CURRENT ROW) END AS douze_mois_hl,
 100.0*(volume_hl*1.0 / LAG(volume_hl,12) OVER (ORDER BY date)-1) AS glissement_pct
FROM base;

CREATE VIEW contributions AS
WITH base AS (
 SELECT campagne,code_dept,departement,categorie,SUM(analyse_hl) AS volume_hl,
 SUM(publie_hl) AS publie_hl,MAX(reconstitue) AS reconstitution
 FROM ventilation WHERE code_dept IN ('11','34')
 GROUP BY campagne,code_dept,departement,categorie
), v AS (
 SELECT *,LAG(volume_hl) OVER(PARTITION BY code_dept,categorie ORDER BY campagne) AS precedent_hl FROM base
)
SELECT *,volume_hl-precedent_hl AS ecart_hl,
 100.0*(volume_hl-precedent_hl)/precedent_hl AS variation_pct,
 100.0*(volume_hl-precedent_hl)/SUM(precedent_hl) OVER(PARTITION BY campagne) AS contribution_points
FROM v;

CREATE VIEW geographie AS
WITH t AS (SELECT campagne, departement, code_dept, SUM(ig_mois_hl) AS volume_hl
FROM flux_ig GROUP BY campagne,departement,code_dept)
SELECT *,100.0*volume_hl/FIRST_VALUE(volume_hl) OVER(PARTITION BY code_dept ORDER BY campagne) AS base100,
100.0*(1.0*volume_hl/LAG(volume_hl) OVER(PARTITION BY code_dept ORDER BY campagne)-1) AS variation_pct
FROM t;

CREATE VIEW disponibilites AS
SELECT date_stock,categorie,couleur,SUM(stock_hl) AS stock_hl
FROM stocks_production WHERE code_dept IN ('11','34')
GROUP BY date_stock,categorie,couleur;

CREATE UNIQUE INDEX previsions_cumulees_key ON previsions_cumulees(serie,modele,horizon,origine);
CREATE UNIQUE INDEX mois_prevision_key ON previsions_mensuelles(serie,modele,pas,origine);
CREATE UNIQUE INDEX produits_key ON stock_codes(code,annee);
CREATE UNIQUE INDEX scenarios_key ON grille(scenario,offre,ajustement);

CREATE VIEW selection_juillet AS SELECT serie,modele,horizon,n,mae,wape,biais
FROM performance WHERE groupe='Juillet';

CREATE VIEW alertes_produits AS
SELECT produit,annee,n-publics AS codes_masques FROM fiches WHERE publics<n;

CREATE UNIQUE INDEX chemin_key ON trajectoires_longues(serie,modele,origine,pas);
CREATE UNIQUE INDEX civil_key ON mois_civils(serie,modele,mois);
CREATE UNIQUE INDEX calendrier_key ON scores_calendrier(serie,modele,periode,groupe);

-- Contrôle indépendant du passage entre deux campagnes et une année civile.
CREATE VIEW controle_calendrier AS
SELECT serie, modele,
    SUM(COALESCE(observe_2026_hl, estime_2026_hl)) AS annee_2026_estimee_hl,
    SUM(COALESCE(estime_2026_hl, 0) +
        CASE WHEN mois<=7 THEN prevu_2027_hl ELSE 0 END) AS campagne_hl,
    SUM(prevu_2027_hl) AS annee_2027_hl,
    SUM(CASE WHEN mois>7 THEN prevu_2027_hl-estime_2026_hl ELSE 0 END) AS decalage_hl
FROM mois_civils GROUP BY serie, modele;
