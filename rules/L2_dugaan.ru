# Strata L2: dugaan penyakit dari pola gejala.
# NOT EXISTS di sini hanya merujuk fakta masukan dan hasil L1, yang sudah lengkap.

PREFIX padi: <http://example.org/padi#>

# @rule R-L2-01
INSERT { ?o padi:didugaTerserang padi:BlasDaun }
WHERE { ?o padi:mencatatGejala padi:BercakRuncingDuaUjung , padi:PusatBercakAbuKeputihan } ;

# @rule R-L2-02
INSERT { ?o padi:didugaTerserang padi:BercakCoklat }
WHERE {
  ?o padi:mencatatGejala padi:BercakBulatOval .
  { ?o padi:mencatatGejala padi:TepiBercakCoklatKemerahan }
  UNION
  { ?o padi:mencatatGejala padi:HaloKuning }
} ;

# @rule R-L2-03
INSERT { ?o padi:didugaTerserang padi:BercakCoklatSempit }
WHERE {
  ?o padi:mencatatGejala padi:GarisCoklatSempitSejajarTulangDaun .
  FILTER NOT EXISTS { ?o padi:mencatatGejala padi:LesiTembusCahaya }
  FILTER NOT EXISTS { ?o padi:indikasiPatogen padi:Bakteri }
} ;

# @rule R-L2-04
INSERT { ?o padi:didugaTerserang padi:LeafScald }
WHERE {
  { ?o padi:mencatatGejala padi:LesiBerzonaDariUjungAtauTepi }
  UNION
  { ?o padi:mencatatGejala padi:HawarDariUjungAtauTepi , padi:DaunTampakTersiram ;
       padi:hasilUjiLendir padi:Jernih }
} ;

# @rule R-L2-05
INSERT { ?o padi:didugaTerserang padi:HawarDaunBakteri }
WHERE {
  ?o padi:mencatatGejala padi:HawarDariUjungAtauTepi .
  { ?o padi:mencatatGejala padi:TepiLesiBergelombang }
  UNION
  { ?o padi:mencatatGejala padi:LendirSepertiEmbunSusu }
  UNION
  { ?o padi:indikasiPatogen padi:Bakteri }
} ;

# @rule R-L2-06
INSERT { ?o padi:didugaTerserang padi:HawarDaunBakteri }
WHERE {
  ?o padi:mencatatGejala padi:Kresek .
  { ?o padi:mencatatGejala padi:LendirKuningSaatPangkalDipencet }
  UNION
  { ?o padi:mencatatGejala padi:TanamanTidakMudahDicabut }
} ;

# @rule R-L2-07
INSERT { ?o padi:didugaTerserang padi:BakteriDaunBergaris }
WHERE { ?o padi:mencatatGejala padi:GarisTipisAntarTulangDaun , padi:LesiTembusCahaya } ;

# @rule R-L2-08
INSERT { ?o padi:didugaTerserang padi:HawarDaunJingga }
WHERE { ?o padi:mencatatGejala padi:BercakJinggaBergarisKeUjungDaun } ;

# @rule R-L2-09
INSERT { ?o padi:didugaTerserang padi:Tungro }
WHERE { ?o padi:mencatatGejala padi:DaunKuningJinggaDariUjung , padi:TanamanKerdil , padi:AnakanBerkurang } ;

# @rule R-L2-10
INSERT { ?o padi:didugaTerserang padi:KerdilRumput }
WHERE { ?o padi:mencatatGejala padi:TanamanKerdil , padi:AnakanBerlebihan , padi:BintikKaratPadaDaun } ;

# @rule R-L2-11
INSERT { ?o padi:didugaTerserang padi:KerdilHampa }
WHERE { ?o padi:mencatatGejala padi:TanamanKerdil , padi:TulangDaunBengkak , padi:DaunHijauTua }
