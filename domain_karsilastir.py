#!/usr/bin/env python3
"""Kullanım: python domain_karsilastir.py noffey [com,net,shop]"""
import json, os, re, sys, urllib.request, urllib.error

PORKBUN = "https://api.porkbun.com/api/json/v3/pricing/get"   # resmi fiyat listesi
DIGMY = "https://ifamsapmecefkyspmojb.supabase.co/functions/v1/public-api/registrars?tld="  # 3. taraf
RDAP_UZANTI = {"com", "net", "org", "shop", "store", "xyz", "online"}

def getir(url):
    istek = urllib.request.Request(url, headers={"User-Agent": "domain-karsilastir/1.0", "Accept": "application/json"})
    with urllib.request.urlopen(istek, timeout=20) as r:
        return json.load(r)

def durum(domain, uzanti):
    if uzanti not in RDAP_UZANTI:
        return "BELİRSİZ (elle kontrol et)"
    try:
        getir("https://rdap.org/domain/" + domain)
        return "DOLU"
    except urllib.error.HTTPError as e:
        return "BOŞ GÖRÜNÜYOR" if e.code == 404 else f"BELİRSİZ (HTTP {e.code})"
    except Exception:
        return "BELİRSİZ (bağlantı hatası)"

def bul(veri, anahtar):
    if isinstance(veri, dict):
        if anahtar in veri:
            return veri[anahtar]
        for v in veri.values():
            s = bul(v, anahtar)
            if s:
                return s
    return None

def sayi(x):
    try:
        return float(str(x).replace(",", ""))
    except ValueError:
        return None

def fiyatlar(uzanti, porkbun):
    sonuc, uyari = {}, []
    try:
        for r in bul(getir(DIGMY + uzanti), "all_registrars") or []:
            sonuc[r["name"]] = (sayi(r.get("price_usd")), sayi(r.get("renewal_usd")))
    except Exception as e:
        uyari.append(f"Çoklu firma kaynağı okunamadı: {e}")
    p = porkbun.get(uzanti)
    if p:  # resmi veri, 3. tarafın Porkbun satırının yerine geçer
        sonuc["Porkbun"] = (sayi(p.get("registration")), sayi(p.get("renewal")))
    satirlar = [(ad, k, y) for ad, (k, y) in sonuc.items() if k is not None and y is not None]
    return sorted(satirlar, key=lambda s: s[1] + 2 * s[2]), uyari

def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    ad = sys.argv[1].strip().lower().split(".")[0]
    if not re.fullmatch(r"[a-z0-9-]{1,63}", ad):
        sys.exit("İsimde sadece İngilizce harf, rakam ve tire kullan.")
    uzantilar = (sys.argv[2] if len(sys.argv) > 2 else "com,net,shop,store").split(",")
    try:
        porkbun = getir(PORKBUN).get("pricing", {})
    except Exception:
        porkbun = {}
    cikti = [f"# {ad} domain karşılaştırması", "Fiyatlar USD. Sıralama 3 yıllık toplama göre."]
    for u in (x.strip().lstrip(".").lower() for x in uzantilar):
        cikti += ["", f"## {ad}.{u}: {durum(f'{ad}.{u}', u)}"]
        satirlar, uyari = fiyatlar(u, porkbun)
        cikti += uyari
        if not satirlar:
            cikti.append("Fiyat bulunamadı.")
            continue
        cikti += ["", "| Firma | İlk yıl | Yenileme | 3 yıl |", "|---|---|---|---|"]
        cikti += [f"| {f} | {k:.2f} | {y:.2f} | {k + 2*y:.2f} |" for f, k, y in satirlar]
        cikti += ["", f"**En avantajlı: {satirlar[0][0]}**"]
    metin = "\n".join(cikti)
    print(metin)
    ozet = os.environ.get("GITHUB_STEP_SUMMARY")
    if ozet:
        with open(ozet, "a", encoding="utf-8") as f:
            f.write(metin + "\n")

if __name__ == "__main__":
    main()
