-- Indicateurs clés du tableau de bord, une ligne par mois, périmètre et indicateur,
-- avec la valeur et l'écart sur un an rédigés en français (écart en points pour les taux)
{% set nbsp = "E'\\u00a0'" %}

with indicateurs as (
    select t.mois, t.libelle_mois, t.perimetre, x.*
    from {{ ref('diff_tableau_bord_direction') }} t
    cross join lateral (values
        (1, 'effectif_permanent', 'Effectif permanent', 'fin de mois', 'agents',
            t.effectif_permanent::numeric, t.effectif_permanent_n1::numeric),
        (2, 'etp_permanent', 'Équivalents temps plein', 'fin de mois', 'etp', t.etp_permanent, t.etp_permanent_n1),
        (3, 'age_moyen', 'Âge moyen', 'fin de mois', 'ans', t.age_moyen, t.age_moyen_n1),
        (4, 'taux_absenteisme', 'Taux d''absentéisme', '12 mois glissants', 'taux',
            t.taux_absenteisme_12_mois, t.taux_absenteisme_12_mois_n1),
        (5, 'taux_absenteisme_mo', 'Taux d''absentéisme pour maladie ordinaire', '12 mois glissants', 'taux',
            t.taux_absenteisme_mo_12_mois, t.taux_absenteisme_mo_12_mois_n1),
        (6, 'cout_absences', 'Coût direct des absences', '12 mois glissants', 'millions',
            t.cout_absences_12_mois, t.cout_absences_12_mois_n1),
        (7, 'masse_salariale', 'Masse salariale chargée des emplois permanents', '12 mois glissants', 'millions',
            t.masse_salariale_12_mois, t.masse_salariale_12_mois_n1),
        (8, 'taux_vacance', 'Taux de vacance des postes', 'fin de mois', 'taux', t.taux_vacance, t.taux_vacance_n1),
        (9, 'part_55_ans_plus', 'Part des agents de 55 ans et plus', 'fin de mois', 'taux',
            t.part_55_ans_plus, t.part_55_ans_plus_n1)
    ) as x(ordre, code_indicateur, indicateur, periode, nature, valeur, valeur_n1)
),

ecarts as (
    select i.*, m.libelle_mois as libelle_mois_n1,
           case when nature = 'taux' then round((valeur - valeur_n1) * 100, 1)
                when nature = 'agents' then valeur - valeur_n1
                else round(valeur - valeur_n1, 1) end as ecart
    from indicateurs i
    join {{ ref('dim_mois') }} m on m.mois = i.mois - interval '12 months'
)

select
    mois, libelle_mois, perimetre, ordre, code_indicateur, indicateur, periode, nature,
    valeur, valeur_n1, libelle_mois_n1,
    ecart,
    case when nature = 'taux' then 'pt' when nature = 'agents' then 'agents' when nature = 'etp' then 'ETP'
         when nature = 'millions' then 'M€' else 'ans' end as unite_ecart,
    coalesce(case nature
        when 'agents' then {{ nombre_fr('valeur') }}
        when 'etp' then {{ nombre_fr('valeur', 1) }}
        when 'taux' then {{ nombre_fr('valeur * 100', 1) }} || {{ nbsp }} || '%'
        when 'millions' then {{ nombre_fr('valeur', 1) }} || {{ nbsp }} || 'M€'
        else {{ nombre_fr('valeur', 1) }} || {{ nbsp }} || 'ans' end, 'non diffusé') as valeur_texte,
    coalesce(case when ecart = 0 then 'stable'
        else case nature
            when 'agents' then {{ signe_fr('ecart') }} || {{ nbsp }} || case when abs(ecart) = 1 then 'agent' else 'agents' end
            when 'etp' then {{ signe_fr('ecart', 1) }} || {{ nbsp }} || 'ETP'
            when 'taux' then {{ signe_fr('ecart', 1) }} || {{ nbsp }} || 'pt'
            when 'millions' then {{ signe_fr('ecart', 1) }} || {{ nbsp }} || 'M€'
            else {{ signe_fr('ecart', 1) }} || {{ nbsp }} || case when abs(ecart) < 2 then 'an' else 'ans' end end
        end || ' par rapport à ' || libelle_mois_n1, 'non diffusé') as ecart_texte
from ecarts
