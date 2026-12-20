select code_motif, libelle_motif, groupe_motif, raison_sante::boolean as raison_sante, compressible::boolean as compressible
from {{ source('brut', 'motifs_absence') }}
