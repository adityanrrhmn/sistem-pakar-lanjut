# Strata L1: abstraksi dari data mentah.
# Satu rule = satu INSERT ... WHERE, diawali baris "# @rule <ID>" dan dipisah titik koma.
# Berkas ini SPARQL Update yang sah, jadi bisa juga dijalankan langsung di GraphDB.

PREFIX padi: <http://example.org/padi#>

# @rule R-L1-01
INSERT { ?o padi:rataLuasDaunSakit ?rata }
WHERE {
  { SELECT ?o (AVG(?x) AS ?rata)
    WHERE { ?o padi:punyaSampel ?s . ?s padi:persenLuasDaunSakit ?x }
    GROUP BY ?o }
} ;

# @rule R-L1-02
INSERT { ?o padi:mencatatGejala padi:GarisCoklatSempitSejajarTulangDaun }
WHERE {
  ?o padi:mencatatLesi ?l .
  ?l padi:bentukLesi padi:Linear ;
     padi:arahLesi padi:SejajarTulangDaun ;
     padi:warnaLesi padi:Coklat ;
     padi:panjangMm ?p ;
     padi:lebarMm ?w .
  FILTER(?p >= 2 && ?p <= 10 && ?w <= 1.5)
} ;

# @rule R-L1-03
INSERT { ?o padi:mencatatGejala padi:Kresek }
WHERE {
  ?o padi:padaFase ?f ;
     padi:mencatatGejala padi:DaunMenggulungHijauKeabuan , padi:BibitLayuMengering .
  FILTER(?f IN (padi:Bibit, padi:Anakan))
} ;

# @rule R-L1-04
INSERT { ?o padi:indikasiPatogen padi:Bakteri }
WHERE { ?o padi:hasilUjiLendir padi:Keruh } ;

# @rule R-L1-05
INSERT { ?o padi:kondisiMendukung padi:HawarDaunBakteri }
WHERE {
  ?o padi:suhuUdara ?t ;
     padi:kelembapanRelatif ?rh .
  FILTER(?t >= 25 && ?t <= 34 && ?rh > 70)
} ;

# @rule R-L1-06
INSERT { ?o padi:kondisiMendukung padi:BercakCoklat }
WHERE {
  ?o padi:suhuUdara ?t ;
     padi:kelembapanRelatif ?rh ;
     padi:lamaDaunBasahJam ?j .
  FILTER(?t >= 16 && ?t <= 36 && ?rh >= 86 && ?j >= 8)
}
