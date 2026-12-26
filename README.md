# Makine Öğrenmesiyle SQL Injection Tespiti

Yazılan bir sorgunun SQL Injection saldırısı olup olmadığını tespit eden web uygulaması. Kararı bir makine öğrenmesi modeli (Random Forest) ve bilinen saldırı kalıplarını tanıyan kurallar birlikte verir.

![Analiz sonucu ekranı](rapor/gorseller/12_sonuc.png)

## Kurulum

Python 3.12 veya daha yeni bir sürüm gerekir.

```bash
git clone https://github.com/NBurakE23/sql-injection-tespiti.git
cd sql-injection-tespiti
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows'ta dördüncü satır yerine `.venv\Scripts\activate` yazılır.

## Çalıştırma

```bash
uvicorn main:app --app-dir backend
```

- Site: http://localhost:8000
- Uç noktaların listesi: http://localhost:8000/docs

Eğitilmiş model repoda hazır geldiği için siteyi açmak için notebook'ları çalıştırmak gerekmez.

## Ekranlar

1. **Girdi analizi:** Yazarken hızlı kontrol yapar, tehlikede kırmızı uyarı verir.
2. **Analiz sonucu:** Saldırı var/yok, modelin güveni, tehlike seviyesi ve şüpheli unsurlar.
3. **Model performansı:** Üç modelin tablo ve grafikle karşılaştırması.
4. **Analiz geçmişi:** Arama, filtreleme ve geçmişi temizleme.

## Uç noktalar

| Uç nokta | Görevi |
|---|---|
| `POST /api/analiz` | Tam analiz yapar ve geçmişe kaydeder |
| `POST /api/hizli` | Yazarken kullanılan hızlı kontrol, kaydetmez |
| `GET /api/gecmis` | Geçmişi listeler (`ara` ve `sonuc` ile süzülür) |
| `DELETE /api/gecmis` | Geçmişi temizler |
| `GET /api/modeller` | Modellerin performans metriklerini verir |

## Test sonuçları

| Model | Precision | Recall | F1 | Kaçan saldırı | Yanlış alarm |
|---|---|---|---|---|---|
| **Random Forest** | 0,9996 | 0,9920 | **0,9958** | 18 | 1 |
| Logistic Regression | 0,9987 | 0,9863 | 0,9924 | 31 | 3 |
| Naive Bayes | 0,8589 | 0,9823 | 0,9165 | 40 | 365 |

Test setinde 6.163 sorgu var. Model, 5 katlı çapraz doğrulamadaki F1 değerine göre seçildi. Notebook başka bir bilgisayarda çalıştırılınca sayılar biraz değişebilir (denemede Random Forest F1 0,9951 çıktı).

## Klasörler

- `notebooks/`: veri analizi (`01`) ve model geliştirme (`02`)
- `backend/`: FastAPI servisi, kurallar ve kayıtlı model
- `frontend/`: web arayüzü (tek HTML dosyası)
- `data/`: veri setinin indirme bilgisi
- `rapor/`: grafikler ve ekran görüntüleri
- `SQL_Injection_Tespiti_Rapor.pdf`: proje raporu

## Notebook'ları çalıştırma

Önce veri setini indir ([data/README.md](data/README.md)), sonra:

```bash
jupyter notebook
```

`notebooks` klasöründeki dosyaları sırayla çalıştır.

## Sınırlar

Bu bir ders projesidir. Gerçek bir uygulamada SQL Injection'a karşı asıl korunma yolu parametreli sorgudur; bu araç onun yerine geçmez.
