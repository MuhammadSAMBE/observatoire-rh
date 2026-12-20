-- Deux arrêts consolidés d'un même agent ne se chevauchent pas
select a.arret_id, b.arret_id as arret_chevauche
from {{ ref('int_arrets') }} a
join {{ ref('int_arrets') }} b
    on a.agent_id = b.agent_id and a.arret_id < b.arret_id
   and a.date_debut <= b.date_fin and b.date_debut <= a.date_fin
