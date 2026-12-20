{% test positif(model, column_name) %}
select * from {{ model }} where {{ column_name }} < 0
{% endtest %}

{% test combinaison_unique(model, colonnes) %}
select {{ colonnes | join(', ') }}, count(*)
from {{ model }}
group by {{ colonnes | join(', ') }}
having count(*) > 1
{% endtest %}

{% test entre(model, column_name, minimum, maximum) %}
select * from {{ model }} where {{ column_name }} < {{ minimum }} or {{ column_name }} > {{ maximum }}
{% endtest %}
