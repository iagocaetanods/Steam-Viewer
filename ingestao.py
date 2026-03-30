import requests
import psycopg2
from datetime import datetime
import time

# ==============================
# CONFIG BANCO
# ==============================
DB_CONFIG = {
    "dbname": "Steam Viewer",
    "user": "postgres",
    "password": "1711",
    "host": "localhost",
    "port": "5432"
}

# ==============================
# CACHE EM MEMÓRIA
# ==============================
game_cache = {}

# ==============================
# TEMPO ARREDONDADO (IMPORTANTE)
# ==============================
def get_rounded_time():
    now = datetime.now()
    return now.replace(second=0, microsecond=0)

# ==============================
# API PRINCIPAL (Steam)
# ==============================
def get_steam_data():
    url = "https://api.steampowered.com/ISteamChartsService/GetMostPlayedGames/v1/"
    
    try:
        response = requests.get(url)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"❌ Erro ao buscar dados da Steam: {e}")
        return None

# ==============================
# API DETALHES (nome do jogo)
# ==============================
def get_game_name(appid):
    if appid in game_cache:
        return game_cache[appid]

    url = f"https://store.steampowered.com/api/appdetails?appids={appid}"

    try:
        response = requests.get(url).json()

        if response[str(appid)]['success']:
            name = response[str(appid)]['data']['name']
        else:
            name = None

        game_cache[appid] = name
        return name

    except Exception as e:
        print(f"⚠️ Erro ao buscar nome do appid {appid}: {e}")
        return None

# ==============================
# PROCESSAMENTO
# ==============================
def process_games(data):
    if not data:
        return []

    games = data['response']['ranks']
    processed = []

    for game in games:
        appid = game.get('appid')
        rank = game.get('rank')
        players = game.get('peak_in_game')

        name = get_game_name(appid)

        processed.append({
            "appid": appid,
            "name": name,
            "player_count": players,
            "rank": rank
        })

        # evita sobrecarga na API
        time.sleep(0.2)

    return processed

# ==============================
# SALVAR NO BANCO (UPSERT)
# ==============================
def save_to_db(games):
    if not games:
        print("⚠️ Nenhum dado para salvar.")
        return

    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()

        # 🔥 IMPORTANTE: mesmo timestamp para toda execução
        collected_time = get_rounded_time()

        for game in games:
            cursor.execute("""
                INSERT INTO staging.games (appid, name, player_count, rank, collected_at)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (appid, collected_at)
                DO UPDATE SET
                    name = EXCLUDED.name,
                    player_count = EXCLUDED.player_count,
                    rank = EXCLUDED.rank
            """, (
                game['appid'],
                game['name'],
                game['player_count'],
                game['rank'],
                collected_time
            ))

        conn.commit()
        cursor.close()
        conn.close()

        print(f"✅ {len(games)} registros inseridos/atualizados.")

    except Exception as e:
        print(f"❌ Erro ao salvar no banco: {e}")

# ==============================
# MAIN
# ==============================
if __name__ == "__main__":
    print("🔄 Coletando dados da Steam...")

    data = get_steam_data()

    print("⚙️ Processando dados...")
    games = process_games(data)

    print("💾 Salvando no banco...")
    save_to_db(games)

    print("🚀 Pipeline finalizado com sucesso!")
