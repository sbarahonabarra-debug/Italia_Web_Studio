import pandas as pd
import numpy as np
import time
from serpapi import GoogleSearch
import re

API_KEY = "bfd77570f8d22eed102ee243c25a7c2437d0826f5731ad3b11a0f126d5b753c7"


# ======================================================
# 1) FILTRO PROFESIONAL — Determinar si una URL es web oficial
# ======================================================
def es_web_oficial(url):

    if url is None or not isinstance(url, str):
        return False, "url_nula"

    url = url.lower().strip()

    # NO son web oficial
    blacklist = [
        "ubereats", "rappi", "pedidosya", "justeat",
        "tripadvisor", "yelp", "instagram", "facebook",
        "google.com/maps", "/maps", "google",
        "tenpo", "linktr", "menu", "linktree",
        "/order", "/delivery", "/menu"
    ]
    if any(b in url for b in blacklist):
        return False, "blacklist"

    # Dominio permitido
    dominios_validos = [".cl", ".com", ".net", ".org", ".restaurant", ".cafe"]

    if not any(d in url for d in dominios_validos):
        return False, "dominio_invalido"

    # Subrutas sospechosas
    if re.search(r"/(order|delivery|menu|reservas|takeaway)", url):
        return False, "subruta_delivery"

    return True, "valido"


# ======================================================
# 2) Scrape desde Google Maps
# ======================================================
def buscar_en_maps(query):
    print(f"→ Buscando en Maps: {query}")

    params = {
        "engine": "google_maps",
        "type": "search",
        "ll": "@-33.4428,-70.6241,13.5z",
        "q": query,
        "api_key": API_KEY,
    }

    resultados = []
    next_token = None

    while True:
        if next_token:
            params["next_page_token"] = next_token

        search = GoogleSearch(params).get_dict()

        if "local_results" in search:
            resultados.extend(search["local_results"])

        next_token = search.get("serpapi_pagination", {}).get("next_page_token")
        if not next_token:
            break

        time.sleep(1)

    return resultados


# ======================================================
# 3) Buscar sitio oficial en Google Search
# ======================================================
def buscar_web_google(nombre):
    params = {
        "engine": "google",
        "q": f"{nombre} restaurante sitio oficial",
        "num": 5,
        "api_key": API_KEY,
    }

    data = GoogleSearch(params).get_dict()
    lista = data.get("organic_results", [])

    for r in lista:
        url = r.get("link")
        if not url:
            continue

        ok, motivo = es_web_oficial(url)
        if ok:
            return url, motivo

    return None, "no_encontrado"


# ======================================================
# 4) Buscar redes sociales
# ======================================================
def buscar_redes(nombre):
    params = {
        "engine": "google",
        "q": f"{nombre} instagram facebook",
        "num": 5,
        "api_key": API_KEY,
    }

    data = GoogleSearch(params).get_dict()
    lista = data.get("organic_results", [])

    ig, fb = None, None

    for r in lista:
        link = r.get("link", "")
        if "instagram.com" in link and ig is None:
            ig = link
        if "facebook.com" in link and fb is None:
            fb = link

    return ig, fb


# ======================================================
# 5) MAIN SCRAPER PRO V3 FINAL
# ======================================================
def main():
    print("→ Iniciando SCRAPER PRO V3 FINAL...\n")

    QUERIES = ["restaurant", "café", "pizzeria", "burger", "bar", "pastelería"]

    todos = []
    for q in QUERIES:
        todos.extend(buscar_en_maps(q))

    df = pd.DataFrame(todos).drop_duplicates(subset=["title", "address"])
    print(f"→ Total crudo: {len(df)} registros")

    # ----------------------------------------------------
    # Crear columnas con dtype object (evita warnings)
    # ----------------------------------------------------
    df["website_maps"] = (
        df["website"].astype("object") if "website" in df else pd.Series([None]*len(df), dtype="object")
    )
    df["website_google"] = pd.Series([None]*len(df), dtype="object")
    df["origen_web"] = pd.Series([None]*len(df), dtype="object")
    df["motivo_descartado"] = pd.Series([None]*len(df), dtype="object")
    df["instagram"] = pd.Series([None]*len(df), dtype="object")
    df["facebook"] = pd.Series([None]*len(df), dtype="object")

    print("\n→ Verificando webs oficiales y redes sociales...\n")

    for idx, row in df.iterrows():

        # ==========================================
        # 1) Evaluar URL de Google Maps
        # ==========================================
        url_maps = row["website_maps"]
        ok, motivo = es_web_oficial(url_maps)

        if ok:
            df.at[idx, "website_google"] = url_maps
            df.at[idx, "origen_web"] = "maps"
            df.at[idx, "motivo_descartado"] = "valido"
        else:
            df.at[idx, "motivo_descartado"] = motivo

            # ==========================================
            # 2) Buscar sitio en Google Search
            # ==========================================
            url_search, motivo2 = buscar_web_google(row["title"])
            if url_search:
                df.at[idx, "website_google"] = url_search
                df.at[idx, "origen_web"] = "google"
                df.at[idx, "motivo_descartado"] = motivo2

        # ==========================================
        # 3) Redes sociales
        # ==========================================
        ig, fb = buscar_redes(row["title"])
        df.at[idx, "instagram"] = ig
        df.at[idx, "facebook"] = fb

        time.sleep(0.5)

    # ----------------------------------------------------
    # Clasificación oficial
    # ----------------------------------------------------
    def clasificar(row):
        if pd.notna(row["website_google"]):
            return "TIENE WEB OFICIAL"
        if pd.notna(row["instagram"]) or pd.notna(row["facebook"]):
            return "SOLO REDES"
        return "NO TIENE WEB"

    df["estado_web"] = df.apply(clasificar, axis=1)

    df_final = df[[
        "title", "address", "rating", "reviews", "type",
        "website_google", "origen_web", "motivo_descartado",
        "instagram", "facebook", "estado_web",
    ]]

    df_final = df_final.rename(columns={
        "title": "nombre",
        "address": "direccion",
        "type": "categoria",
    })

    df_final.to_csv("restaurantes_barrio_italia_PRO_v3.csv", index=False, encoding="utf-8")

    print("✔ SCRAPER FINAL DEPURADO")
    print("✔ Archivo generado: restaurantes_barrio_italia_PRO_v3.csv\n")
    print("📌 Resumen Realista:")
    print(f"Locales totales:  {len(df_final)}")
    print(f"Con web oficial:  {sum(df_final['estado_web']=='TIENE WEB OFICIAL')}")
    print(f"Solo redes:       {sum(df_final['estado_web']=='SOLO REDES')}")
    print(f"Sin web:          {sum[df_final['estado_web']=='NO TIENE WEB']}")
    print("\nListo para ventas reales 💼🔥")


if __name__ == "__main__":
    main()
