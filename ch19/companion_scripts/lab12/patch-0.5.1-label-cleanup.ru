PREFIX skos: <http://www.w3.org/2004/02/skos/core#> PREFIX saf: <https://example.org/saffron#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
# a well-meant 'cleanup': category concepts keep one label each
DELETE { ?c skos:altLabel ?l } WHERE { ?c skos:inScheme saf:CategoryScheme ; skos:altLabel ?l } ;
DELETE { ?o owl:versionInfo ?v } INSERT { ?o owl:versionInfo "0.5.1" } WHERE { ?o owl:versionInfo ?v }