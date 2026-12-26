"""Bilinen SQL Injection kalıpları. Hızlı kontrolde ve tam analizde kullanılır."""
import re

from metin import normalize

# (ad, desen, ciddiyet, güçlü mü, açıklama)
# Güçlü kural: tek başına saldırı kararı verdirir. Diğerleri sadece şüpheli unsur olarak gösterilir.
KURALLAR = [
    ("Sistem komutu", r"\bxp_cmdshell\b|\bsp_addlogin\b|\bsp_oacreate\b|\bexec master\b",
     3, True, "Veritabanı sunucusunda komut çalıştırmaya çalışır"),
    ("Dosya erişimi", r"\bload_file\(|\binto (?:out|dump)file\b",
     3, True, "Sunucudaki dosyaları okumaya veya yazmaya çalışır"),
    ("Eklenen ikinci komut", r";(?:drop|delete|insert|update|exec|create|alter|truncate|shutdown)\b",
     3, True, "Noktalı virgülden sonra yeni bir komut çalıştırır"),
    ("UNION ile veri çekme", r"^(?!select\b|\(|with\b)(?:.*[\d'\")])?\W*\bunion(?: all| distinct)?\W*select\b",
     2, True, "Başka tablolardaki verileri sonuca ekler"),
    ("Zaman gecikmesi", r"\b(?:pg_)?sleep\([\d_]|\bbenchmark\(|\bwaitfor delay\b",
     2, True, "Cevabı geciktirerek veri sızdırır (kör SQLi)"),
    ("Her zaman doğru koşul", r"\b(?:or|and)\b\W*(\w+)['\"]?=['\"]?\1\b",
     2, True, "1=1 gibi bir koşulla kontrolü atlatır"),
    ("Tırnak kapatıp yorum", r"['\"]\)*;?(?:--|#$)",
     2, True, "Tırnağı kapatır, sorgunun kalanını yorum yapar"),
    ("Şema bilgisi", r"\b(?:information_schema|sysobjects|syscolumns|sqlite_master|all_tables)\b",
     2, False, "Tablo ve sütun adlarını öğrenmeye çalışır"),
    ("Karakter kodlama", r"\b(?:char|chr)\(|\b0x[0-9a-f]{4,}|/\*.*?\*/",
     1, False, "Metni kodlayarak veya bölerek gizler"),
    ("SQL yorumu", r"--|#$", 1, False, "Sorgunun kalanını devre dışı bırakabilir"),
    ("SQL komutu", r"\b(?:select .*from|select\*from|insert into|delete from|drop table|union)\b",
     1, False, "Girdide SQL komutu var"),
    ("Tırnak işareti", r"['\"]", 1, False, "Metin alanını kapatmak için kullanılabilir"),
]
KURALLAR = [(ad, re.compile(d, re.DOTALL), c, g, a) for ad, d, c, g, a in KURALLAR]


def unsurlari_bul(sorgu):
    """Sorguda eşleşen kuralları, eşleşen parçayla birlikte döndürür."""
    metin = normalize(sorgu)
    bulunan = []
    for ad, desen, ciddiyet, guclu, aciklama in KURALLAR:
        m = desen.search(metin)
        if m:
            bulunan.append({"ad": ad, "parca": m.group(0)[:60], "ciddiyet": ciddiyet,
                            "guclu": guclu, "aciklama": aciklama})
    return bulunan


def guclu_mu(sorgu):
    return any(u["guclu"] for u in unsurlari_bul(sorgu))
