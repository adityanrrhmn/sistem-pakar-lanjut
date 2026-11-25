# Strata L5: alert, dijalankan paling akhir.
# IRI alert dibentuk dari IRI pengamatan dan jenis alert, sehingga rule yang sama
# tidak membuat node baru di setiap putaran dan fixpoint pasti tercapai.

PREFIX padi: <http://example.org/padi#>

# @rule R-L5-01
INSERT { ?a a padi:Alert ; padi:jenisAlert padi:PerluUjiLaboratorium ; padi:tentang ?o }
WHERE {
  ?o padi:didugaTerserang padi:HawarDaunBakteri , padi:BakteriDaunBergaris .
  BIND(IRI(CONCAT(STR(?o), "-alert-PerluUjiLaboratorium")) AS ?a)
} ;

# @rule R-L5-02
INSERT { ?a a padi:Alert ; padi:jenisAlert padi:KonfirmasiSerologi ; padi:tentang ?o }
WHERE {
  ?o padi:didugaTerserang padi:Tungro .
  FILTER NOT EXISTS { ?o padi:hasilUjiSerologi padi:Positif }
  BIND(IRI(CONCAT(STR(?o), "-alert-KonfirmasiSerologi")) AS ?a)
} ;

# @rule R-L5-03
INSERT { ?a a padi:Alert ; padi:jenisAlert padi:LakukanUjiLendir ; padi:tentang ?o }
WHERE {
  ?o padi:didugaTerserang ?p .
  ?p a padi:PenyakitBakteri .
  FILTER NOT EXISTS { ?o padi:hasilUjiLendir ?h }
  BIND(IRI(CONCAT(STR(?o), "-alert-LakukanUjiLendir")) AS ?a)
} ;

# @rule R-L5-04
INSERT { ?a a padi:Alert ; padi:jenisAlert padi:KetahananVarietasDidugaPatah ; padi:tentang ?o }
WHERE {
  ?o padi:menanamVarietas ?v ;
     padi:reaksiLapanganHDB ?r .
  ?v padi:tahanTerhadap padi:HawarDaunBakteri .
  FILTER(?r IN (padi:Rentan, padi:SangatRentan))
  BIND(IRI(CONCAT(STR(?o), "-alert-KetahananVarietasDidugaPatah")) AS ?a)
} ;

# @rule R-L5-05
INSERT { ?a a padi:Alert ; padi:jenisAlert padi:CekIzinBahanAktif ; padi:tentang ?o }
WHERE {
  ?o padi:punyaRekomendasi ?t .
  ?t a padi:TindakanKimia .
  BIND(IRI(CONCAT(STR(?o), "-alert-CekIzinBahanAktif")) AS ?a)
} ;

# @rule R-L5-06
INSERT { ?a a padi:Alert ; padi:jenisAlert padi:RisikoKematianTanaman ; padi:tentang ?o }
WHERE {
  ?o padi:didugaTerserang padi:BlasDaun ;
     padi:padaFase ?f .
  FILTER(?f IN (padi:Bibit, padi:Anakan))
  BIND(IRI(CONCAT(STR(?o), "-alert-RisikoKematianTanaman")) AS ?a)
}
