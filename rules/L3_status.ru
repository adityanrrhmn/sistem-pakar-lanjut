# Strata L3: skor, keparahan, dan status.
# Urutan penting: R-L3-01 (skor tiap rumpun) harus selesai sebelum R-L3-02
# (keparahan), dan R-L3-02 sebelum R-L3-03 dan R-L3-04. Engine menjalankan rule
# berurutan dalam satu putaran, jadi urutan di berkas ini jangan diubah.

PREFIX padi: <http://example.org/padi#>

# @rule R-L3-01
INSERT { ?s padi:skorHDB ?skor }
WHERE {
  ?o padi:didugaTerserang padi:HawarDaunBakteri ;
     padi:punyaSampel ?s .
  ?s padi:persenLuasDaunSakit ?x .
  BIND(IF(?x = 0, 0, IF(?x <= 5, 1, IF(?x <= 12, 3, IF(?x <= 25, 5, IF(?x <= 50, 7, 9))))) AS ?skor)
} ;

# @rule R-L3-02
INSERT { ?o padi:keparahanHDB ?kp }
WHERE {
  { SELECT ?o ((SUM(?v) / (9 * COUNT(?s))) * 100 AS ?kp)
    WHERE {
      ?o padi:didugaTerserang padi:HawarDaunBakteri ;
         padi:punyaSampel ?s .
      ?s padi:skorHDB ?v
    }
    GROUP BY ?o }
} ;

# @rule R-L3-03
INSERT {
  ?o padi:status padi:MencapaiAmbangKerusakan ;
     padi:tambahanKehilanganHasilMin ?min ;
     padi:tambahanKehilanganHasilMax ?max
}
WHERE {
  ?o padi:keparahanHDB ?k .
  FILTER(?k >= 20)
  BIND(((?k - 20) / 10) * 5 AS ?min)
  BIND(((?k - 20) / 10) * 7 AS ?max)
} ;

# @rule R-L3-04
INSERT { ?o padi:reaksiLapanganHDB ?reaksi }
WHERE {
  ?o padi:keparahanHDB ?k .
  BIND(IF(?k <= 5, padi:Tahan,
       IF(?k <= 12, padi:AgakTahan,
       IF(?k <= 25, padi:AgakRentan,
       IF(?k <= 50, padi:Rentan, padi:SangatRentan)))) AS ?reaksi)
} ;

# @rule R-L3-05
INSERT { ?o padi:berisikoBerkembangCepat ?p }
WHERE { ?o padi:didugaTerserang ?p ; padi:kondisiMendukung ?p } ;

# @rule R-L3-06
INSERT { ?o padi:tingkatSerangan padi:Berat }
WHERE { ?o padi:rataLuasDaunSakit ?r . FILTER(?r > 25) }
