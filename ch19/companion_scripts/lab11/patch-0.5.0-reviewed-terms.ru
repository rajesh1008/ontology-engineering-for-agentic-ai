PREFIX saf: <https://example.org/saffron#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX prov: <http://www.w3.org/ns/prov#>
PREFIX dct: <http://purl.org/dc/terms/>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
DELETE { <https://example.org/saffron> owl:versionInfo ?v } INSERT { <https://example.org/saffron> owl:versionInfo "0.5.0" }
WHERE { <https://example.org/saffron> owl:versionInfo ?v } ;
INSERT DATA {
saf:E07 skos:altLabel "door lock"@en .
saf:E04 skos:altLabel "grinding"@en .
saf:ConsumableScheme a skos:ConceptScheme .
saf:RinseAid a skos:Concept ; skos:inScheme saf:ConsumableScheme ; skos:prefLabel "Rinse aid"@en ; skos:editorialNote "Consumable customers must buy; agents should be able to name it."@en ; prov:wasDerivedFrom saf:SB_07 ; prov:wasAttributedTo "reviewer:priya (fictional service-knowledge lead)" ; dct:created "2026-11-28T02:37:59+00:00"^^xsd:dateTime .
saf:ComponentScheme a skos:ConceptScheme .
saf:SealedSystem a skos:Concept ; skos:inScheme saf:ComponentScheme ; skos:prefLabel "Sealed system"@en ; skos:editorialNote "Refrigeration sealed system; referenced by SB-01; useful for safety rules."@en ; prov:wasDerivedFrom saf:SB_01 ; prov:wasAttributedTo "reviewer:priya (fictional service-knowledge lead)" ; dct:created "2026-11-28T02:37:59+00:00"^^xsd:dateTime .
}