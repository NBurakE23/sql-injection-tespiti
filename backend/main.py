"""SQL Injection tespit servisi. Çalıştırma: uvicorn main:app --reload --app-dir backend"""
import json
import sqlite3
import time
from contextlib import closing
from datetime import datetime
from pathlib import Path

import joblib
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from kurallar import unsurlari_bul
from metin import normalize

KLASOR = Path(__file__).resolve().parent
VERITABANI = KLASOR / "gecmis.db"
MODEL = joblib.load(KLASOR / "model.joblib")
METRIKLER = json.loads((KLASOR / "metrikler.json").read_text(encoding="utf-8"))
ESIK = 0.5

app = FastAPI(title="SQL Injection Tespit Servisi")


def baglan():
    db = sqlite3.connect(VERITABANI)
    db.row_factory = sqlite3.Row
    return db


with closing(baglan()) as db, db:
    db.execute("""CREATE TABLE IF NOT EXISTS gecmis (
        id INTEGER PRIMARY KEY AUTOINCREMENT, zaman TEXT, sorgu TEXT, saldiri INTEGER,
        olasilik REAL, guven REAL, tehlike TEXT, karar_kaynagi TEXT, unsurlar TEXT)""")


class Istek(BaseModel):
    sorgu: str = Field(min_length=1, max_length=10000, examples=["' OR 1=1 --"])


def tehlike_seviyesi(saldiri, olasilik, unsurlar):
    ciddiyet = max((u["ciddiyet"] for u in unsurlar), default=0)
    if not saldiri:
        return "Düşük" if olasilik >= 0.25 or ciddiyet >= 2 else "Yok"
    if ciddiyet == 3:
        return "Kritik"
    return "Yüksek" if ciddiyet == 2 or olasilik >= 0.9 else "Orta"


def karar_ver(sorgu):
    """Model ve kuralların ortak kararı. Hızlı kontrol de tam analiz de bunu kullanır, yani çelişmezler."""
    olasilik = float(MODEL.predict_proba([normalize(sorgu)])[0, 1])
    unsurlar = unsurlari_bul(sorgu)
    model_saldiri = olasilik >= ESIK
    kural_saldiri = any(u["guclu"] for u in unsurlar)
    saldiri = model_saldiri or kural_saldiri
    if model_saldiri and kural_saldiri:
        kaynak = "model ve kural"
    elif kural_saldiri:
        kaynak = "kural"
    else:
        kaynak = "model"
    return saldiri, olasilik, unsurlar, kaynak


@app.post("/api/analiz", summary="Tam analiz: model + kurallar, geçmişe kaydeder")
def analiz(istek: Istek):
    saldiri, olasilik, unsurlar, kaynak = karar_ver(istek.sorgu)
    sonuc = {
        "zaman": datetime.now().isoformat(timespec="seconds"),
        "sorgu": istek.sorgu,
        "saldiri": saldiri,
        "olasilik": round(olasilik, 4),
        # Modelin verilen karara güveni. Kararı sadece kural verdiyse 0,5'in altında kalır.
        "guven": round(olasilik if saldiri else 1 - olasilik, 4),
        "tehlike": tehlike_seviyesi(saldiri, olasilik, unsurlar),
        "karar_kaynagi": kaynak,
        "unsurlar": unsurlar,
    }
    kayit = {**sonuc, "saldiri": int(saldiri), "unsurlar": json.dumps(unsurlar, ensure_ascii=False)}
    with closing(baglan()) as db, db:
        imlec = db.execute(
            """INSERT INTO gecmis (zaman, sorgu, saldiri, olasilik, guven, tehlike, karar_kaynagi, unsurlar)
            VALUES (:zaman, :sorgu, :saldiri, :olasilik, :guven, :tehlike, :karar_kaynagi, :unsurlar)""", kayit)
        sonuc["id"] = imlec.lastrowid
    return sonuc


@app.post("/api/hizli", summary="Yazarken yapılan kontrol: model + kurallar, kaydetmez")
def hizli(istek: Istek):
    basla = time.perf_counter()
    saldiri, olasilik, unsurlar, kaynak = karar_ver(istek.sorgu)
    if saldiri:
        durum = "tehlikeli"
    elif unsurlar:
        durum = "supheli"
    else:
        durum = "temiz"
    return {"durum": durum, "unsurlar": [u["ad"] for u in unsurlar],
            "olasilik": round(olasilik, 4), "karar_kaynagi": kaynak,
            "sure_ms": round((time.perf_counter() - basla) * 1000, 3)}


@app.get("/api/gecmis", summary="Geçmiş analizleri listeler")
def gecmis(ara: str = "", sonuc: str = "hepsi"):
    # Kullanıcı girdisi ? ile gönderilir, SQL metnine eklenmez (SQLi'ye karşı doğru yöntem).
    sql, degerler = "SELECT * FROM gecmis WHERE instr(lower(sorgu), lower(?)) > 0", [ara]
    if sonuc in ("saldiri", "normal"):
        sql += " AND saldiri = ?"
        degerler.append(int(sonuc == "saldiri"))
    with closing(baglan()) as db:
        satirlar = db.execute(sql + " ORDER BY id DESC", degerler).fetchall()
    return [{**dict(s), "saldiri": bool(s["saldiri"]), "unsurlar": json.loads(s["unsurlar"])} for s in satirlar]


@app.delete("/api/gecmis", summary="Geçmişi tamamen temizler")
def gecmisi_temizle():
    with closing(baglan()) as db, db:
        silinen = db.execute("DELETE FROM gecmis").rowcount
    return {"silinen": silinen}


@app.get("/api/modeller", summary="Karşılaştırılan modellerin metrikleri")
def modeller():
    return METRIKLER


# Web arayüzü (Adım 5'te frontend klasörüne eklenecek)
app.mount("/", StaticFiles(directory=KLASOR.parent / "frontend", html=True), name="site")
