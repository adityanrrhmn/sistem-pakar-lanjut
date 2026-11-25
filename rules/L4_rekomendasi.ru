# Strata L4: rekomendasi.
# R-L4-08 memakai hierarki kelas, jadi butuh closure OWL sebelum rules dijalankan.

PREFIX padi: <http://example.org/padi#>

# @rule R-L4-01
INSERT { ?o padi:punyaRekomendasi padi:TanamVarietasTahan }
WHERE {
  ?o padi:didugaTerserang ?p .
  FILTER NOT EXISTS { ?o padi:menanamVarietas ?v . ?v padi:tahanTerhadap ?p }
} ;

# @rule R-L4-02
INSERT { ?o padi:punyaRekomendasi padi:PupukNSesuaiKebutuhanDanDipecah }
WHERE {
  ?o padi:didugaTerserang ?p ;
     padi:pemupukanN padi:Tinggi .
  FILTER(?p IN (padi:BlasDaun, padi:HawarDaunBakteri, padi:LeafScald, padi:HawarDaunJingga, padi:BakteriDaunBergaris))
} ;

# @rule R-L4-03
INSERT { ?o padi:punyaRekomendasi padi:SanitasiLahan }
WHERE {
  ?o padi:didugaTerserang ?p .
  FILTER(?p IN (padi:HawarDaunBakteri, padi:BakteriDaunBergaris, padi:LeafScald, padi:BercakCoklatSempit,
                padi:Tungro, padi:KerdilRumput, padi:KerdilHampa))
} ;

# @rule R-L4-04
INSERT { ?o padi:punyaRekomendasi padi:PerbaikiDrainase , padi:KeringkanLahanSaatBera }
WHERE {
  ?o padi:didugaTerserang ?p .
  FILTER(?p IN (padi:HawarDaunBakteri, padi:BakteriDaunBergaris))
} ;

# @rule R-L4-05
INSERT { ?o padi:punyaRekomendasi padi:GenangiSawah }
WHERE { ?o padi:didugaTerserang padi:BlasDaun } ;

# @rule R-L4-06
INSERT { ?o padi:punyaRekomendasi padi:PerbaikiKesuburanTanah , padi:PerlakuanBenihAirPanas }
WHERE { ?o padi:didugaTerserang padi:BercakCoklat } ;

# @rule R-L4-07
INSERT { ?o padi:punyaRekomendasi padi:PupukKaliumCukup }
WHERE { ?o padi:didugaTerserang padi:BercakCoklatSempit ; padi:statusKaliumTanah padi:Kahat } ;

# @rule R-L4-08
INSERT { ?o padi:punyaRekomendasi padi:TanamSerempak }
WHERE { ?o padi:didugaTerserang ?p . ?p a padi:PenyakitVirus } ;

# @rule R-L4-09
INSERT { ?o padi:punyaRekomendasi padi:FungisidaSistemikTriazolAtauStrobilurin }
WHERE { ?o padi:didugaTerserang padi:BlasDaun ; padi:padaFase padi:KeluarMalai } ;

# @rule R-L4-10
INSERT { ?o padi:punyaRekomendasi padi:SemprotPropikonazol }
WHERE {
  ?o padi:didugaTerserang padi:BercakCoklatSempit ;
     padi:padaFase ?f .
  FILTER(?f IN (padi:Bunting, padi:KeluarMalai))
} ;

# @rule R-L4-11
INSERT { ?o padi:punyaRekomendasi padi:FungisidaTembaga }
WHERE {
  ?o padi:didugaTerserang padi:BakteriDaunBergaris ;
     padi:tingkatSerangan padi:Berat ;
     padi:padaFase padi:KeluarMalai
}
