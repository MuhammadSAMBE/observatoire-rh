-- Garde le titre de niveau 1 dans la mise en page : Quarto déplace dans son propre en-tête
-- un titre de niveau 1 placé en premier dans son bloc : un repère vide le précède donc.
function Div(div)
  local premier = div.content[1]
  if FORMAT:match("html") and premier and premier.t == "Header" and premier.level == 1 then
    div.content:insert(1, pandoc.RawBlock("html", '<span id="contenu"></span>'))
    return div
  end
end
