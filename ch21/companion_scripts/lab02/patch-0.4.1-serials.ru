# Patch 0.4.1 (shapes): accept the legacy SN-nnn serial format used on early FlameLine units.
# Decision D-17 (fictional): the data is right, the 0.3 pattern was too narrow. Owner: service data steward.
PREFIX sh:  <http://www.w3.org/ns/shacl#>
PREFIX saf: <https://example.org/saffron#>
DELETE { ?p sh:pattern ?old ; sh:message ?oldmsg }
INSERT { ?p sh:pattern "^([A-Z0-9]+-[0-9]{4}|SN-[0-9]{3})$" ;
            sh:message "Serial number must look like FL340-2291 (or SN-441 for legacy FlameLine units)." }
WHERE  { saf:ApplianceShape sh:property ?p . ?p sh:path saf:serialNumber ; sh:pattern ?old ; sh:message ?oldmsg }
