-- Boutons et encadrés des applications publiées, lus dans _applications.yml.
-- Un lien ou un bloc qui porte l'attribut application="nom" disparaît si l'adresse de cette application est vide ;
-- sinon, les liens "#application" qu'il contient pointent vers l'adresse et s'ouvrent dans un nouvel onglet.

local adresses = {}

local function lire(meta)
  if meta.applications then
    for nom, valeur in pairs(meta.applications) do
      adresses[nom] = pandoc.utils.stringify(valeur.adresse or "")
    end
  end
end

local function pointer(lien, adresse)
  if lien.target == "#application" then
    lien.target = adresse
    lien.attributes["target"] = "_blank"
    lien.attributes["rel"] = "noopener"
  end
  return lien
end

local function adresse_de(element)
  local nom = element.attributes["application"]
  if not nom then return nil end
  element.attributes["application"] = nil
  return adresses[nom] or ""
end

local function lien(element)
  local adresse = adresse_de(element)
  if adresse == nil then return nil end
  if adresse == "" then return {} end
  return pointer(element, adresse)
end

local function bloc(element)
  local adresse = adresse_de(element)
  if adresse == nil then return nil end
  if adresse == "" then return {} end
  return element:walk({ Link = function(l) return pointer(l, adresse) end })
end

return { { Meta = lire }, { Div = bloc, Link = lien } }
