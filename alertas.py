import json, os, re, unicodedata, urllib.request
from pathlib import Path

URL = "https://senapred.cl/alertas"
VISTOS = Path("vistos.json")

ZONAS = """o'higgins, cachapoal, colchagua, cardenal caro, rancagua, codegua, coinco,
coltauco, donihue, graneros, las cabras, machali, malloa, mostazal, olivar, peumo,
pichidegua, quinta de tilcoco, rengo, requinoa, san vicente, pichilemu, la estrella,
litueche, marchigue, navidad, paredones, san fernando, chepica, chimbarongo, lolol,
nancagua, palmilla, peralillo, placilla, pumanque, santa cruz"""
ZONAS = [z.strip() for z in ZONAS.replace("\n", " ").split(",")]


def normalizar(texto):
    texto = texto.replace("\u2019", "'").lower()
    texto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def interesa(titulo):
    t = normalizar(titulo)
    if "alerta roja" not in t or re.search(r"cancela|comuna de o'higgins", t):
        return False
    return any(re.search(rf"\b{re.escape(z)}\b", t) for z in ZONAS)


def leer_alertas():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        navegador = p.chromium.launch()
        pagina = navegador.new_page(timezone_id="America/Santiago")
        pagina.goto(URL)
        pagina.wait_for_selector('a[href^="/alerta/"]', timeout=60000)
        alertas = [(a.get_attribute("href"), " ".join(a.inner_text().split()))
                   for a in pagina.query_selector_all('a[href^="/alerta/"]')]
        navegador.close()
    return alertas


def avisar(texto, enlace):
    peticion = urllib.request.Request(
        f"https://ntfy.sh/{os.environ['NTFY_TOPIC']}",
        data=texto.encode(),
        headers={"Title": "ALERTA ROJA O'Higgins", "Priority": "urgent", "Click": enlace},
    )
    urllib.request.urlopen(peticion, timeout=30)


def main():
    vistos = set(json.loads(VISTOS.read_text())) if VISTOS.exists() else set()
    for href, titulo in leer_alertas():
        if href not in vistos and interesa(titulo):
            avisar(titulo, "https://senapred.cl" + href)
            vistos.add(href)
    VISTOS.write_text(json.dumps(sorted(vistos)))


if __name__ == "__main__":
    main()
