-- Typographie française du site : espace fine insécable avant « : ; ? ! % € » et avant les guillemets fermants,
-- après les guillemets ouvrants, et entre les tranches de trois chiffres (5 568), pour éviter les coupures de ligne.

local FINE = "\u{202F}"

local function commence_par(texte, motifs)
  for _, m in ipairs(motifs) do
    if texte:sub(1, #m) == m then return true end
  end
  return false
end

local function finit_par(texte, motif)
  return #texte >= #motif and texte:sub(-#motif) == motif
end


local function insecable(precedent, suivant)
  if precedent.t ~= "Str" or suivant.t ~= "Str" then return false end
  local a, b = precedent.text, suivant.text
  if commence_par(b, { ":", ";", "?", "!", "%", "€", "»" }) then return true end
  if finit_par(a, "«") then return true end
  -- tranches de chiffres : « 5 568 », « 18 471 471 », et unité qui suit un nombre (« 11,4 M€ »)
  if a:match("%d$") and b:match("^%d%d%d") then return true end
  if a:match("%d$") and commence_par(b, { "M€", "k€" }) then return true end
  return false
end

function Inlines(elements)
  local resultat = pandoc.List()
  local i = 1
  while i <= #elements do
    local e = elements[i]
    if e.t == "Space" and i > 1 and i < #elements and insecable(resultat[#resultat], elements[i + 1]) then
      resultat[#resultat] = pandoc.Str(resultat[#resultat].text .. FINE .. elements[i + 1].text)
      i = i + 2
    else
      resultat:insert(e)
      i = i + 1
    end
  end
  return resultat
end
