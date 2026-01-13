import pandas as pd
import requests
from collections import defaultdict
from itertools import combinations
import psycopg2
from pandas import Timestamp
from sqlalchemy import text, ForeignKey, nullsfirst
from sqlalchemy import create_engine
from sqlalchemy import create_engine, MetaData, Table, Column, Integer, String, insert, select, update, func, delete
from sqlalchemy.orm import registry, sessionmaker
from sqlalchemy.dialects import postgresql
from sqlalchemy.testing.suite.test_reflection import metadata
from datetime import datetime
from sqlalchemy import TIMESTAMP
from sqlalchemy import Float
import re

pd.set_option('display.max_columns', None)
pd.set_option('display.width', 2000)
pd.set_option('display.expand_frame_repr', False)
pd.set_option('display.max_colwidth', None)


API_KEY = "Bearer " # your api
HEADERS = {"Authorization": API_KEY, "Accept": "application/json"}

def get_top_players_by_country(country_code):
    response = requests.get(f"https://api.brawlstars.com/v1/rankings/{country_code}/players", headers=HEADERS)
    players = response.json()["items"]
    return pd.DataFrame(players)[["tag", "name"]][:50]

df_ua = get_top_players_by_country("UA")
# df_de = get_top_players_by_country("DE")
# df_gb = get_top_players_by_country("GB")
#
# df_all_top_players = pd.concat([df_ua, df_de, df_gb], ignore_index=True)

df_all_top_players = get_top_players_by_country("UA")

battles_data = []
battles_data_solo_shd = []
battles_data_duo_shd = []
battles_data_trio_shd = []
battles_data_duels = []


engine = create_engine("postgresql://postgres:**********************/bsactual")
metadata = MetaData()
battles_db = Table("battles", metadata, autoload_with=engine)
# players_db = Table("players", metadata, autoload_with=engine)

with engine.begin() as connection:
    result = connection.execute(
        select(func.max(battles_db.c.battle_id))
    )
    max_id = result.scalar()

with engine.begin() as connection:
    result = connection.execute(
        select(func.max(battles_db.c.battle_time))
    )
    max_date = result.scalar()

indexx = 1 + max_id

def get_battle_logs(row):
    global indexx
    try :
        url = f"https://api.brawlstars.com/v1/players/{row["tag"].replace('#', '%23')}/battlelog"
    except (AttributeError, IndexError, KeyError, TypeError):
        return
    response = requests.get(url, headers=HEADERS)
    if response.status_code == 200:

        battle_items = response.json().get("items", [])
        for battle in battle_items:
            battle_time_str = battle.get("battleTime")
            if not battle_time_str:
                continue

            try:
                battle_time = datetime.strptime(battle_time_str, "%Y%m%dT%H%M%S.%fZ")
            except ValueError:
                continue

            if max_date and battle_time <= max_date:
                continue

            battle_info = battle.get("battle", {})

            if battle_info.get("mode") == "duels":
                players = battle_info.get("players", [])
                if not players or len(players) != 2:
                    continue
                try:
                    player_tags = [
                        (players[i]["tag"] if i < len(players) else None)
                        for _ in players[:1] for i in range(2)
                    ]
                    player_names = [
                        (players[i]["name"] if i < len(players) else None)
                        for _ in players[:1] for i in range(2)
                    ]
                    brawlers = [
                        (players[i]["brawlers"][j]["name"] if i < len(players) and j < len(
                            players[i]["brawlers"]) else None)
                        for _ in players[:1] for i in range(2) for j in range(3)
                    ]
                except (IndexError, KeyError, TypeError) as e:
                    print(f"Ошибка при разборе команд: {e}")
                    continue

                battle_info = {
                    "battle_id" : indexx,
                    "player_name": row["name"],
                    "player_tag": row["tag"],
                    "battle_time": battle.get("battleTime"),
                    "mode": battle_info.get("mode"),
                    "duration": battle_info.get("duration"),
                    "result": battle_info.get("result"),
                    "type": battle_info.get("type"),
                    "map": battle.get("event", {}).get("map"),
                    "player1_tag": player_tags[0],
                    "player2_tag": player_tags[1],
                    "player1": player_names[0],
                    "player2": player_names[1],
                    "brawler1": brawlers[0],
                    "brawler2": brawlers[1],
                    "brawler3": brawlers[2],
                    "brawler4": brawlers[3],
                    "brawler5": brawlers[4],
                    "brawler6": brawlers[5]
                }
                indexx += 1
                battles_data_duels.append(battle_info)

            if battle_info.get("mode") == "duoShowdown":
                teams = battle_info.get("teams", [])
                if len(teams) == 4:
                    if not teams or len(teams) != 4:

                        continue
                    try:
                        player_tags = [
                            (team[i]["tag"] if i < len(team) else None)
                            for team in teams[:4] for i in range(3)
                        ]

                        player_names = [
                            (team[i]["name"] if i < len(team) else None)
                            for team in teams[:4] for i in range(3)
                        ]

                        brawlers = [
                            (team[i]["brawler"]["name"] if i < len(team) and "brawler" in team[i] else None)
                            for team in teams[:4] for i in range(3)
                        ]
                    except (IndexError, KeyError, TypeError) as e:
                        # print(f"Ошибка при разборе команд: {e}")
                        continue

                    battle_info = {
                        "battle_id": indexx,
                        "player_name": row["name"],
                        "player_tag": row["tag"],
                        "battle_time": battle.get("battleTime"),
                        "mode": "trioShowdown",
                        "type": battle_info.get("type"),
                        "map": battle.get("event", {}).get("map"),
                        "trophy_change": battle_info.get("trophyChange"),
                        "player1_tag": player_tags[0],
                        "player2_tag": player_tags[1],
                        "player3_tag": player_tags[2],
                        "player4_tag": player_tags[3],
                        "player5_tag": player_tags[4],
                        "player6_tag": player_tags[5],
                        "player7_tag": player_tags[6],
                        "player8_tag": player_tags[7],
                        "player9_tag": player_tags[8],
                        "player10_tag": player_tags[9],
                        "player11_tag": player_tags[10],
                        "player12_tag": player_tags[11],
                        "player1": player_names[0],
                        "player2": player_names[1],
                        "player3": player_names[2],
                        "player4": player_names[3],
                        "player5": player_names[4],
                        "player6": player_names[5],
                        "player7": player_names[6],
                        "player8": player_names[7],
                        "player9": player_names[8],
                        "player10": player_names[9],
                        "player11": player_names[10],
                        "player12": player_names[11],
                        "brawler1": brawlers[0],
                        "brawler2": brawlers[1],
                        "brawler3": brawlers[2],
                        "brawler4": brawlers[3],
                        "brawler5": brawlers[4],
                        "brawler6": brawlers[5],
                        "brawler7": brawlers[6],
                        "brawler8": brawlers[7],
                        "brawler9": brawlers[8],
                        "brawler10": brawlers[9],
                        "brawler11": brawlers[10],
                        "brawler12": brawlers[11]
                    }
                    battles_data_trio_shd.append(battle_info)
                    indexx+=1

                if len(teams) == 5:
                    if not teams or len(teams) != 5:
                        # print(1)
                        continue
                    try:
                        player_tags = [
                            (team[i]["tag"] if i < len(team) else None)
                            for team in teams[:5] for i in range(2)
                        ]

                        player_names = [
                            (team[i]["name"] if i < len(team) else None)
                            for team in teams[:5] for i in range(2)
                        ]

                        brawlers = [
                            (team[i]["brawler"]["name"] if i < len(team) and "brawler" in team[i] else None)
                            for team in teams[:5] for i in range(2)
                        ]
                    except (IndexError, KeyError, TypeError) as e:
                        # print(f"Ошибка при разборе команд: {e}")
                        continue

                    battle_info = {
                        "battle_id": indexx,
                        "player_name": row["name"],
                        "player_tag": row["tag"],
                        "battle_time": battle.get("battleTime"),
                        "mode": battle_info.get("mode"),
                        "type": battle_info.get("type"),
                        "map": battle.get("event", {}).get("map"),
                        "trophy_change": battle_info.get("trophyChange"),
                        "player1_tag": player_tags[0],
                        "player2_tag": player_tags[1],
                        "player3_tag": player_tags[2],
                        "player4_tag": player_tags[3],
                        "player5_tag": player_tags[4],
                        "player6_tag": player_tags[5],
                        "player7_tag": player_tags[6],
                        "player8_tag": player_tags[7],
                        "player9_tag": player_tags[8],
                        "player10_tag": player_tags[9],
                        "player1": player_names[0],
                        "player2": player_names[1],
                        "player3": player_names[2],
                        "player4": player_names[3],
                        "player5": player_names[4],
                        "player6": player_names[5],
                        "player7": player_names[6],
                        "player8": player_names[7],
                        "player9": player_names[8],
                        "player10": player_names[9],
                        "brawler1": brawlers[0],
                        "brawler2": brawlers[1],
                        "brawler3": brawlers[2],
                        "brawler4": brawlers[3],
                        "brawler5": brawlers[4],
                        "brawler6": brawlers[5],
                        "brawler7": brawlers[6],
                        "brawler8": brawlers[7],
                        "brawler9": brawlers[8],
                        "brawler10": brawlers[9]
                    }

                    battles_data_duo_shd.append(battle_info)
                    indexx+=1

            if battle_info.get("mode") == "soloShowdown":
                players = battle_info.get("players", [])

                if not players or len(players) < 10:
                    continue

                try:
                    player_tags = [
                        (players[i]["tag"] if i < len(players) else None)
                        for i in range(10)
                    ]

                    player_names = [
                        (players[i]["name"] if i < len(players) else None)
                        for i in range(10)
                    ]

                    brawlers = [
                        (players[i]["brawler"]["name"] if i < len(players) and "brawler" in players[i] else None)
                        for i in range(10)
                    ]
                except (IndexError, KeyError, TypeError) as e:
                    # print(f"Ошибка при разборе игроков: {e}")
                    continue

                battle_info = {
                    "battle_id": indexx,
                    "player_name": row["name"],
                    "player_tag": row["tag"],
                    "battle_time": battle.get("battleTime"),
                    "mode": battle_info.get("mode"),
                    "type": battle_info.get("type"),
                    "map": battle.get("event", {}).get("map"),
                    "trophy_change": battle_info.get("trophyChange"),
                    "player1_tag": player_tags[0],
                    "player2_tag": player_tags[1],
                    "player3_tag": player_tags[2],
                    "player4_tag": player_tags[3],
                    "player5_tag": player_tags[4],
                    "player6_tag": player_tags[5],
                    "player7_tag": player_tags[6],
                    "player8_tag": player_tags[7],
                    "player9_tag": player_tags[8],
                    "player10_tag": player_tags[9],
                    "player1": player_names[0],
                    "player2": player_names[1],
                    "player3": player_names[2],
                    "player4": player_names[3],
                    "player5": player_names[4],
                    "player6": player_names[5],
                    "player7": player_names[6],
                    "player8": player_names[7],
                    "player9": player_names[8],
                    "player10": player_names[9],
                    "brawler1": brawlers[0],
                    "brawler2": brawlers[1],
                    "brawler3": brawlers[2],
                    "brawler4": brawlers[3],
                    "brawler5": brawlers[4],
                    "brawler6": brawlers[5],
                    "brawler7": brawlers[6],
                    "brawler8": brawlers[7],
                    "brawler9": brawlers[8],
                    "brawler10": brawlers[9]
                }
                battles_data_solo_shd.append(battle_info)
                indexx+=1

            if battle_info.get("mode") not in ["soloShowdown", "duoShowdown","trioShowdown"]:
                teams = battle_info.get("teams", [])
                if not teams or len(teams) < 2:
                    continue
                try:
                    player_tags = [
                        (team[i]["tag"] if i < len(team) else None)
                        for team in teams[:2] for i in range(3)
                    ]

                    player_names = [
                        (team[i]["name"] if i < len(team) else None)
                        for team in teams[:2] for i in range(3)
                    ]

                    brawlers = [
                        (team[i]["brawler"]["name"] if i < len(team) else None)
                        for team in teams[:2] for i in range(3)
                    ]
                except (IndexError, KeyError, TypeError):
                    continue

                try:
                    star_player = battle_info.get("starPlayer", {}).get("tag")
                except (AttributeError, IndexError, KeyError, TypeError):
                    continue

                battle_info = {
                    "battle_id": indexx,
                    "player_name": row["name"],
                    "player_tag": row["tag"],
                    "battle_time": battle.get("battleTime"),
                    "mode": battle_info.get("mode"),
                    "type": battle_info.get("type"),
                    "map": battle.get("event", {}).get("map"),
                    "duration": battle_info.get("duration"),
                    "result": battle_info.get("result"),
                    "trophy_change": battle_info.get("trophyChange"),
                    "star_player": star_player,
                    "player1_tag": player_tags[0],
                    "player2_tag": player_tags[1],
                    "player3_tag": player_tags[2],
                    "player4_tag": player_tags[3],
                    "player5_tag": player_tags[4],
                    "player6_tag": player_tags[5],
                    "player1": player_names[0],
                    "player2": player_names[1],
                    "player3": player_names[2],
                    "player4": player_names[3],
                    "player5": player_names[4],
                    "player6": player_names[5],
                    "brawler1": brawlers[0],
                    "brawler2": brawlers[1],
                    "brawler3": brawlers[2],
                    "brawler4": brawlers[3],
                    "brawler5": brawlers[4],
                    "brawler6": brawlers[5]
                }
                battles_data.append(battle_info)
                indexx+=1

    else:
         print(f"Ошибка запроса ({response.status_code}): {response.text}")


for _, row in df_all_top_players.iterrows():
    get_battle_logs(row)
#

if (len(battles_data)!= 0):
    df_battles = pd.DataFrame(battles_data)
    df_battles = df_battles.sort_values("battle_time")
    #print(df_battles[:2])
if (len(battles_data_solo_shd)!= 0):
    df_battles_data_solo_shd = pd.DataFrame(battles_data_solo_shd)
    df_battles_data_solo_shd = df_battles_data_solo_shd.sort_values("battle_time")
    #print(df_battles_data_solo_shd[:2])
if (len(battles_data_duo_shd) != 0):
    df_battles_data_duo_shd = pd.DataFrame(battles_data_duo_shd)
    df_battles_data_duo_shd = df_battles_data_duo_shd.sort_values("battle_time")
    #print(df_battles_data_duo_shd[:2])
if (len(battles_data_trio_shd) != 0):
    df_battles_data_trio_shd = pd.DataFrame(battles_data_trio_shd)
    df_battles_data_trio_shd = df_battles_data_trio_shd.sort_values("battle_time")
    #print(df_battles_data_trio_shd[:2])
if (len(battles_data_duels) != 0):
    df_battles_data_duels = pd.DataFrame(battles_data_duels)
    df_battles_data_duels = df_battles_data_duels.sort_values("battle_time")
    #print(df_battles_data_duels[:2])

df_clean_battles_data_battle_duels = pd.DataFrame()
df_clean_battles_data_battle_trio = pd.DataFrame()
df_clean_battles_data_battle_duo = pd.DataFrame()
df_clean_solo_shd_data_battle = pd.DataFrame()
df_clean_battles_data_battle = pd.DataFrame()

df_clean_battles_data_player = pd.DataFrame()
df_clean_battles_data_player_solo = pd.DataFrame()
df_clean_battles_data_player_duo = pd.DataFrame()
df_clean_battles_data_player_trio = pd.DataFrame()
df_clean_battles_data_player_duels = pd.DataFrame()

# battles_data prepare
def replace_columns_battles_data(row):
    if (row["player_tag"] not in [row["player1_tag"],row["player2_tag"],row["player3_tag"]]):
        player1_tag = row["player1_tag"]
        player2_tag = row["player2_tag"]
        player3_tag = row["player3_tag"]

        row["player1_tag"] = row["player4_tag"]
        row["player2_tag"] = row["player5_tag"]
        row["player3_tag"] = row["player6_tag"]

        row["player4_tag"] = player1_tag
        row["player5_tag"] = player2_tag
        row["player6_tag"] = player3_tag


        player1 = row["player1"]
        player2 = row["player2"]
        player3 = row["player3"]

        row["player1"] = row["player4"]
        row["player2"] = row["player5"]
        row["player3"] = row["player6"]

        row["player4"] = player1
        row["player5"] = player2
        row["player6"] = player3


        brawler1 = row["brawler1"]
        brawler2 = row["brawler2"]
        brawler3 = row["brawler3"]

        row["brawler1"] = row["brawler4"]
        row["brawler2"] = row["brawler5"]
        row["brawler3"] = row["brawler6"]

        row["brawler4"] = brawler1
        row["brawler5"] = brawler2
        row["brawler6"] = brawler3

    return row

if(len(battles_data) != 0):

    df_battles = df_battles
    df_battles = df_battles.apply(replace_columns_battles_data, axis='columns')


    df_tags_battles_data = df_battles.melt(
        id_vars=["battle_id","player_name", "player_tag", "battle_time", "mode", "type", "map", "duration", "result", "trophy_change", "star_player",
                 "player1", "player2", "player3", "player4", "player5", "player6",
                 "brawler1", "brawler2", "brawler3", "brawler4", "brawler5", "brawler6"],
        value_vars=["player1_tag", "player2_tag", "player3_tag", "player4_tag", "player5_tag", "player6_tag"],
        var_name="tag_column",
        value_name="tag_value"
    )

    df_names_battles_data = df_tags_battles_data.melt(
        id_vars=["battle_id","player_name", "player_tag", "battle_time", "mode", "type", "map", "duration", "result", "trophy_change", "star_player",
                 "tag_column", "tag_value",
                 "brawler1", "brawler2", "brawler3", "brawler4", "brawler5", "brawler6"],
        value_vars=["player1", "player2", "player3", "player4", "player5", "player6"],
        var_name="name_column",
        value_name="name_value"
    )

    df_long_battles_data = df_names_battles_data.melt(
        id_vars=["battle_id","player_name", "player_tag", "battle_time", "mode", "type", "map", "duration", "result", "trophy_change", "star_player",
                 "tag_column", "tag_value", "name_column", "name_value"],
        value_vars=["brawler1", "brawler2", "brawler3", "brawler4", "brawler5", "brawler6"],
        var_name="brawler_column",
        value_name="brawler_value"
    )

    df_long_battles_data["slot_tag"] = df_long_battles_data["tag_column"].str.extract(r'(\d)').astype(float)
    df_long_battles_data["slot_name"] = df_long_battles_data["name_column"].str.extract(r'(\d)').astype(float)
    df_long_battles_data["slot_brawler"] = df_long_battles_data["brawler_column"].str.extract(r'(\d)').astype(float)

    df_clean_battles_data = df_long_battles_data[
        (df_long_battles_data["slot_tag"] == df_long_battles_data["slot_name"]) &
        (df_long_battles_data["slot_tag"] == df_long_battles_data["slot_brawler"])
    ].drop(columns=["slot_tag", "slot_name", "slot_brawler"])
    #print(df_clean_battles_data.sort_values(["battle_time","tag_column"]))



#battles_data_solo_shd prepare

def replace_columns_battles_data_solo_shd(row):
    for i in range(9):
        if row["player_tag"] == row[f"player{i+2}_tag"]:
            var_tag = row["player1_tag"]
            row["player1_tag"] = row[f"player{i+2}_tag"]
            row[f"player{i + 2}_tag"] = var_tag

            var_player = row["player1"]
            row["player1"] = row[f"player{i + 2}"]
            row[f"player{i + 2}"] = var_player

            var_brawler = row["brawler1"]
            row["brawler1"] = row[f"brawler{i + 2}"]
            row[f"brawler{i + 2}"] = var_brawler
            break

    return row

if(len(battles_data_solo_shd) != 0):
    df_battles_data_solo_shd = df_battles_data_solo_shd
    df_battles_data_solo_shd = df_battles_data_solo_shd.apply(replace_columns_battles_data_solo_shd, axis='columns')
    #print(df_battles_data_solo_shd)

    df_tags_df_battles_data_solo_shd = df_battles_data_solo_shd.melt(
        id_vars=["battle_id","player_name", "player_tag", "battle_time", "mode", "type", "map", "trophy_change",
                 "player1", "player2", "player3", "player4", "player5", "player6","player7", "player8", "player9", "player10",
                 "brawler1", "brawler2", "brawler3", "brawler4", "brawler5", "brawler6", "brawler7", "brawler8", "brawler9", "brawler10"],
        value_vars=["player1_tag", "player2_tag", "player3_tag", "player4_tag", "player5_tag", "player6_tag", "player7_tag", "player8_tag", "player9_tag", "player10_tag"],
        var_name="tag_column",
        value_name="tag_value"
    )

    df_names_df_battles_data_solo_shd = df_tags_df_battles_data_solo_shd.melt(
        id_vars=["battle_id","player_name", "player_tag", "battle_time", "mode", "type", "map", "trophy_change",
                 "tag_column", "tag_value",
                 "brawler1", "brawler2", "brawler3", "brawler4", "brawler5", "brawler6", "brawler7", "brawler8", "brawler9", "brawler10"],
        value_vars=["player1", "player2", "player3", "player4", "player5", "player6","player7", "player8", "player9", "player10"],
        var_name="name_column",
        value_name="name_value"
    )

    df_long_df_battles_data_solo_shd = df_names_df_battles_data_solo_shd.melt(
        id_vars=["battle_id","player_name", "player_tag", "battle_time", "mode", "type", "map", "trophy_change",
                 "tag_column", "tag_value", "name_column", "name_value"],
        value_vars=["brawler1", "brawler2", "brawler3", "brawler4", "brawler5", "brawler6", "brawler7", "brawler8", "brawler9", "brawler10"],
        var_name="brawler_column",
        value_name="brawler_value"
    )

    df_long_df_battles_data_solo_shd["slot_tag"] = df_long_df_battles_data_solo_shd["tag_column"].str.extract(r'(\d+)').astype(float)
    df_long_df_battles_data_solo_shd["slot_name"] = df_long_df_battles_data_solo_shd["name_column"].str.extract(r'(\d+)').astype(float)
    df_long_df_battles_data_solo_shd["slot_brawler"] = df_long_df_battles_data_solo_shd["brawler_column"].str.extract(r'(\d+)').astype(float)

    df_clean_df_battles_data_solo_shd= df_long_df_battles_data_solo_shd[
        (df_long_df_battles_data_solo_shd["slot_tag"] == df_long_df_battles_data_solo_shd["slot_name"]) &
        (df_long_df_battles_data_solo_shd["slot_tag"] == df_long_df_battles_data_solo_shd["slot_brawler"])
    ].drop(columns=["slot_tag", "slot_name", "slot_brawler"])
    #print(df_clean_df_battles_data_solo_shd.sort_values(["battle_time","tag_column"]))


#battles_data_duo_shd prepare

def replace_columns_battles_data_duo_shd(row):
    for i in range(9):
        if row["player_tag"] == row[f"player{i+2}_tag"]:
            slot = i + 2
            if slot == 1:
                return row  # уже на месте

            if slot % 2 == 1:
                m = slot + 1
            else:
                m = slot - 1


            var_tag1 = row["player1_tag"]
            var_tag2 = row["player2_tag"]
            row["player1_tag"] = row[f"player{slot}_tag"]
            row["player2_tag"] = row[f"player{m}_tag"]
            row[f"player{slot}_tag"] = var_tag1
            row[f"player{m}_tag"] = var_tag2

            var_player1 = row["player1"]
            var_player2 = row["player2"]
            row["player1"] = row[f"player{slot}"]
            row["player2"] = row[f"player{m}"]
            row[f"player{slot}"] = var_player1
            row[f"player{m}"] = var_player2

            var_brawler1 = row["brawler1"]
            var_brawler2 = row["brawler2"]
            row["brawler1"] = row[f"brawler{slot}"]
            row["brawler2"] = row[f"brawler{m}"]
            row[f"brawler{slot}"] = var_brawler1
            row[f"brawler{m}"] = var_brawler2

            break

    return row


if(len(battles_data_duo_shd) != 0):
    df_battles_data_duo_shd = df_battles_data_duo_shd
    df_battles_data_duo_shd = df_battles_data_duo_shd.apply(replace_columns_battles_data_duo_shd, axis='columns')


    df_tags_df_battles_data_duo_shd = df_battles_data_duo_shd.melt(
        id_vars=["battle_id","player_name", "player_tag", "battle_time", "mode", "type", "map", "trophy_change",
                 "player1", "player2", "player3", "player4", "player5", "player6","player7", "player8", "player9", "player10",
                 "brawler1", "brawler2", "brawler3", "brawler4", "brawler5", "brawler6", "brawler7", "brawler8", "brawler9", "brawler10"],
        value_vars=["player1_tag", "player2_tag", "player3_tag", "player4_tag", "player5_tag", "player6_tag", "player7_tag", "player8_tag", "player9_tag", "player10_tag"],
        var_name="tag_column",
        value_name="tag_value"
    )

    df_names_df_battles_data_duo_shd = df_tags_df_battles_data_duo_shd.melt(
        id_vars=["battle_id","player_name", "player_tag", "battle_time", "mode", "type", "map", "trophy_change",
                 "tag_column", "tag_value",
                 "brawler1", "brawler2", "brawler3", "brawler4", "brawler5", "brawler6", "brawler7", "brawler8", "brawler9", "brawler10"],
        value_vars=["player1", "player2", "player3", "player4", "player5", "player6","player7", "player8", "player9", "player10"],
        var_name="name_column",
        value_name="name_value"
    )

    df_long_df_battles_data_duo_shd = df_names_df_battles_data_duo_shd.melt(
        id_vars=["battle_id","player_name", "player_tag", "battle_time", "mode", "type", "map", "trophy_change",
                 "tag_column", "tag_value", "name_column", "name_value"],
        value_vars=["brawler1", "brawler2", "brawler3", "brawler4", "brawler5", "brawler6", "brawler7", "brawler8", "brawler9", "brawler10"],
        var_name="brawler_column",
        value_name="brawler_value"
    )

    df_long_df_battles_data_duo_shd["slot_tag"] = df_long_df_battles_data_duo_shd["tag_column"].str.extract(r'(\d+)').astype(float)
    df_long_df_battles_data_duo_shd["slot_name"] = df_long_df_battles_data_duo_shd["name_column"].str.extract(r'(\d+)').astype(float)
    df_long_df_battles_data_duo_shd["slot_brawler"] = df_long_df_battles_data_duo_shd["brawler_column"].str.extract(r'(\d+)').astype(float)

    df_clean_df_battles_data_duo_shd= df_long_df_battles_data_duo_shd[
        (df_long_df_battles_data_duo_shd["slot_tag"] == df_long_df_battles_data_duo_shd["slot_name"]) &
        (df_long_df_battles_data_duo_shd["slot_tag"] == df_long_df_battles_data_duo_shd["slot_brawler"])
    ].drop(columns=["slot_tag", "slot_name", "slot_brawler"])
    #print(df_clean_df_battles_data_duo_shd.sort_values(["battle_time","tag_column"]))


#battles_data_trio_shd prepare

def replace_columns_battles_data_trio_shd(row):

    for i in range(11):
        slot = i + 2
        if row["player_tag"] == row[f"player{slot}_tag"]:

            if slot == 1:
                return row

            start_team = ((slot - 1) // 3) * 3 + 1
            team_slots = [start_team, start_team + 1, start_team + 2]

            current_slots = [1, 2, 3]

            temp_tags = [row[f"player{i}_tag"] for i in current_slots]
            temp_players = [row[f"player{i}"] for i in current_slots]
            temp_brawlers = [row[f"brawler{i}"] for i in current_slots]

            for idx, team_slot in enumerate(team_slots):
                row[f"player{current_slots[idx]}_tag"] = row[f"player{team_slot}_tag"]
                row[f"player{current_slots[idx]}"] = row[f"player{team_slot}"]
                row[f"brawler{current_slots[idx]}"] = row[f"brawler{team_slot}"]

            for idx, team_slot in enumerate(team_slots):
                row[f"player{team_slot}_tag"] = temp_tags[idx]
                row[f"player{team_slot}"] = temp_players[idx]
                row[f"brawler{team_slot}"] = temp_brawlers[idx]

            break

    return row


if len(battles_data_trio_shd) != 0:
    df_battles_data_trio_shd = df_battles_data_trio_shd
    df_battles_data_trio_shd = df_battles_data_trio_shd.apply(replace_columns_battles_data_trio_shd, axis='columns')

    df_tags_df_battles_data_trio_shd = df_battles_data_trio_shd.melt(
        id_vars=["battle_id","player_name", "player_tag", "battle_time", "mode", "type", "map", "trophy_change"] +
                [f"player{i}" for i in range(1,13)] +
                [f"brawler{i}" for i in range(1,13)],
        value_vars=[f"player{i}_tag" for i in range(1,13)],
        var_name="tag_column",
        value_name="tag_value"
    )

    df_names_df_battles_data_trio_shd = df_tags_df_battles_data_trio_shd.melt(
        id_vars=["battle_id","player_name", "player_tag", "battle_time", "mode", "type", "map", "trophy_change",
                 "tag_column", "tag_value"] +
                [f"brawler{i}" for i in range(1,13)],
        value_vars=[f"player{i}" for i in range(1,13)],
        var_name="name_column",
        value_name="name_value"
    )

    df_long_df_battles_data_trio_shd = df_names_df_battles_data_trio_shd.melt(
        id_vars=["battle_id","player_name", "player_tag", "battle_time", "mode", "type", "map", "trophy_change",
                 "tag_column", "tag_value", "name_column", "name_value"],
        value_vars=[f"brawler{i}" for i in range(1,13)],
        var_name="brawler_column",
        value_name="brawler_value"
    )

    df_long_df_battles_data_trio_shd["slot_tag"] = df_long_df_battles_data_trio_shd["tag_column"].str.extract(r'(\d+)').astype(float)
    df_long_df_battles_data_trio_shd["slot_name"] = df_long_df_battles_data_trio_shd["name_column"].str.extract(r'(\d+)').astype(float)
    df_long_df_battles_data_trio_shd["slot_brawler"] = df_long_df_battles_data_trio_shd["brawler_column"].str.extract(r'(\d+)').astype(float)

    df_clean_df_battles_data_trio_shd = df_long_df_battles_data_trio_shd[
        (df_long_df_battles_data_trio_shd["slot_tag"] == df_long_df_battles_data_trio_shd["slot_name"]) &
        (df_long_df_battles_data_trio_shd["slot_tag"] == df_long_df_battles_data_trio_shd["slot_brawler"])
    ].drop(columns=["slot_tag", "slot_name", "slot_brawler"])


    #print(df_clean_df_battles_data_trio_shd.sort_values(["battle_time","tag_column"]))
#
# #battles_data_duels prepare

def replace_columns_duels(row):
    if row["player_tag"] != row["player1_tag"]:

        row["player1_tag"], row["player2_tag"] = row["player2_tag"], row["player1_tag"]

        row["player1"], row["player2"] = row["player2"], row["player1"]

        row["brawler1"], row["brawler4"] = row["brawler4"], row["brawler1"]
        row["brawler2"], row["brawler5"] = row["brawler5"], row["brawler2"]
        row["brawler3"], row["brawler6"] = row["brawler6"], row["brawler3"]

    return row


if len(battles_data_duels) != 0:
    df_duels = df_battles_data_duels.apply(replace_columns_duels, axis=1)

    df_long_df_duels = df_duels.melt(
        id_vars=["battle_id","player_name", "player_tag", "battle_time", "mode", "duration", "result", "type", "map",
                 "player1_tag", "player2_tag", "player1", "player2"],
        value_vars=["brawler1", "brawler2", "brawler3", "brawler4", "brawler5", "brawler6"],
        var_name="brawler_slot",
        value_name="brawler"
    )

    df_long_df_duels["player_number"] = df_long_df_duels["brawler_slot"].apply(lambda x: 1 if x in ["brawler1", "brawler2", "brawler3"] else 2)

    def get_tag(row):
        return row["player1_tag"] if row["player_number"] == 1 else row["player2_tag"]

    def get_name(row):
        return row["player1"] if row["player_number"] == 1 else row["player2"]

    df_long_df_duels["player_tag_individual"] = df_long_df_duels.apply(get_tag, axis=1)
    df_long_df_duels["player_name_individual"] = df_long_df_duels.apply(get_name, axis=1)

    df_long_df_duels = df_long_df_duels.sort_values(["battle_time", "player_number", "brawler_slot"])

    df_long_df_duels = df_long_df_duels.drop(columns=["player1_tag", "player2_tag", "player1", "player2"])

    #print(df_long_df_duels)

if (len(battles_data)!= 0):

    df_clean_battles_data_battle = df_clean_battles_data[[
        "battle_id", "player_name", "player_tag", "battle_time",
        "mode", "type", "map", "duration", "result", "trophy_change"
    ]].drop_duplicates("battle_id")


    df_clean_battles_data_players = []
    def fill_players_df_battles(row):
        player_info = {
            "battle_id": row["battle_id"],
            "star_player": row["star_player"],
            "tag_value": row["tag_value"],
            "name_value": row["name_value"],
            "brawler_value": row["brawler_value"]
        }
        try:
            last_char = row["name_column"][-1]
            if last_char in ['1', '2', '3']:
                player_info["team"] = 1
            else:
                player_info["team"] = 2
        except Exception:
            player_info["team"] = None

        df_clean_battles_data_players.append(player_info)
        return None

    df_clean_battles_data.apply(fill_players_df_battles, axis=1)

    df_clean_battles_data_player = pd.DataFrame(df_clean_battles_data_players)

    df_clean_battles_data_battle["battle_time"] = pd.to_datetime(
        df_clean_battles_data_battle["battle_time"], format="%Y%m%dT%H%M%S.%fZ"
    )

    df_clean_battles_data_battle = df_clean_battles_data_battle.rename(columns={
        "player_name": "name",
        "player_tag": "tag"
    })

    df_clean_battles_data_player = df_clean_battles_data_player.rename(columns={
        "tag_value": "player_tag",
        "name_value": "player_name",
        "brawler_value": "player_brawler",
        "team": "player_team"
    })

    # print(df_clean_battles_data_battle[:1])
    # print(df_clean_battles_data_player[:1])

if len(battles_data_solo_shd)!= 0:

    df_clean_df_battles_data_solo_shd["duration"] = None
    df_clean_df_battles_data_solo_shd["result"] = None

    df_clean_solo_shd_data_battle = df_clean_df_battles_data_solo_shd[[
        "battle_id", "player_name", "player_tag", "battle_time",
        "mode", "type", "map", "duration", "result", "trophy_change"
    ]].drop_duplicates("battle_id")

    df_clean_solo_shd_data_players = []

    def fill_players_df_solo_shd(row):
        player_info = {
            "battle_id": row["battle_id"],
            "star_player": None,
            "tag_value": row["tag_value"],
            "name_value": row["name_value"],
            "brawler_value": row["brawler_value"]
        }
        try:
            last_char = row["name_column"][-1]
            if last_char == '0':
                player_info["team"] = 10
            else:
                player_info["team"] = int(last_char)
        except Exception:
            player_info["team"] = None

        df_clean_solo_shd_data_players.append(player_info)

    df_clean_df_battles_data_solo_shd.apply(fill_players_df_solo_shd, axis=1)

    df_clean_solo_shd_data_battle["battle_time"] = pd.to_datetime(
        df_clean_solo_shd_data_battle["battle_time"], format="%Y%m%dT%H%M%S.%fZ"
    )

    df_clean_solo_shd_data_battle = df_clean_solo_shd_data_battle.rename(columns={
        "player_name": "name",
        "player_tag": "tag"
    })

    df_clean_solo_shd_data_players = pd.DataFrame(df_clean_solo_shd_data_players)

    df_clean_battles_data_player_solo = df_clean_solo_shd_data_players.rename(columns={
        "tag_value": "player_tag",
        "name_value": "player_name",
        "brawler_value": "player_brawler",
        "team": "player_team"
    })

    # print(df_clean_solo_shd_data_battle[:1])
    # print(df_clean_battles_data_player_solo[:1])

if len(battles_data_duo_shd) != 0:

    df_clean_df_battles_data_duo_shd["duration"] = None
    df_clean_df_battles_data_duo_shd["result"] = None


    df_clean_duo_shd_data_battle = df_clean_df_battles_data_duo_shd[[
        "battle_id", "player_name", "player_tag", "battle_time",
        "mode", "type", "map", "duration", "result", "trophy_change"
    ]].drop_duplicates("battle_id")

    df_clean_duo_shd_data_players = []
    def fill_players_df_duo_shd(row):
        player_info = {
            "battle_id": row["battle_id"],
            "star_player": None,
            "tag_value": row["tag_value"],
            "name_value": row["name_value"],
            "brawler_value": row["brawler_value"]
        }
        try:

            match = re.search(r'\d+$', row["name_column"])
            if match:
                player_num = int(match.group())
                player_info["team"] = (player_num + 1) // 2
            else:
                player_info["team"] = None
        except Exception:
            player_info["team"] = None

        df_clean_duo_shd_data_players.append(player_info)


    df_clean_df_battles_data_duo_shd.apply(fill_players_df_duo_shd, axis=1)

    df_clean_duo_shd_data_battle["battle_time"] = pd.to_datetime(
        df_clean_duo_shd_data_battle["battle_time"], format="%Y%m%dT%H%M%S.%fZ"
    )

    df_clean_battles_data_battle_duo = df_clean_duo_shd_data_battle.rename(columns={
        "player_name": "name",
        "player_tag": "tag"
    })

    df_clean_duo_shd_data_players = pd.DataFrame(df_clean_duo_shd_data_players)

    df_clean_battles_data_player_duo = df_clean_duo_shd_data_players.rename(columns={
        "tag_value": "player_tag",
        "name_value": "player_name",
        "brawler_value": "player_brawler",
        "team": "player_team"
    })

    # print(df_clean_battles_data_battle_duo[:1])
    # print(df_clean_battles_data_player_duo[:1])

if len(battles_data_trio_shd) != 0:

    df_clean_df_battles_data_trio_shd["duration"] = None
    df_clean_df_battles_data_trio_shd["result"] = None

    df_clean_trio_shd_data_battle = df_clean_df_battles_data_trio_shd[[
        "battle_id", "player_name", "player_tag", "battle_time",
        "mode", "type", "map", "duration", "result", "trophy_change"
    ]].drop_duplicates("battle_id")

    df_clean_trio_shd_data_players = []

    import re
    def fill_players_df_trio_shd(row):
        player_info = {
            "battle_id": row["battle_id"],
            "star_player": None,
            "tag_value": row["tag_value"],
            "name_value": row["name_value"],
            "brawler_value": row["brawler_value"]
        }
        try:
            match = re.search(r'\d+$', row["name_column"])
            if match:
                player_num = int(match.group())
                player_info["team"] = (player_num + 2) // 3
            else:
                player_info["team"] = None
        except Exception:
            player_info["team"] = None

        df_clean_trio_shd_data_players.append(player_info)

    df_clean_df_battles_data_trio_shd.apply(fill_players_df_trio_shd, axis=1)

    df_clean_trio_shd_data_battle["battle_time"] = pd.to_datetime(
        df_clean_trio_shd_data_battle["battle_time"], format="%Y%m%dT%H%M%S.%fZ"
    )

    df_clean_battles_data_battle_trio = df_clean_trio_shd_data_battle.rename(columns={
        "player_name": "name",
        "player_tag": "tag"
    })

    df_clean_trio_shd_data_players = pd.DataFrame(df_clean_trio_shd_data_players)

    df_clean_battles_data_player_trio = df_clean_trio_shd_data_players.rename(columns={
        "tag_value": "player_tag",
        "name_value": "player_name",
        "brawler_value": "player_brawler",
        "team": "player_team"
    })

    # print(df_clean_battles_data_battle_trio[:1])
    # print(df_clean_battles_data_player_trio[:1])

if len(battles_data_duels) != 0:

    if "trophy_change" not in df_long_df_duels.columns:
        df_long_df_duels["trophy_change"] = None

    df_clean_duels_data_battle = df_long_df_duels[[
        "battle_id", "player_name", "player_tag", "battle_time",
        "mode", "type", "map", "duration", "result", "trophy_change"
    ]].drop_duplicates("battle_id")

    df_clean_duels_data_players = []

    def fill_players_df_duels(row):
        player_info = {
            "battle_id": row["battle_id"],
            "star_player": None,
            "tag_value": row["player_tag_individual"],
            "name_value": row["player_name_individual"],
            "brawler_value": row["brawler"],
            "team": int(row["player_number"])
        }
        df_clean_duels_data_players.append(player_info)

    df_long_df_duels.apply(fill_players_df_duels, axis=1)

    df_clean_duels_data_battle["battle_time"] = pd.to_datetime(
        df_clean_duels_data_battle["battle_time"], format="%Y%m%dT%H%M%S.%fZ"
    )

    df_clean_battles_data_battle_duels = df_clean_duels_data_battle.rename(columns={
        "player_name": "name",
        "player_tag": "tag"
    })

    df_clean_duels_data_players = pd.DataFrame(df_clean_duels_data_players)

    df_clean_battles_data_player_duels = df_clean_duels_data_players.rename(columns={
        "tag_value": "player_tag",
        "name_value": "player_name",
        "brawler_value": "player_brawler",
        "team": "player_team"
    })


    # print(df_clean_battles_data_battle_duels[:1])
    # print(df_clean_battles_data_player_duels[:1])


battle_frames = [
    df_clean_battles_data_battle_duels,
    df_clean_battles_data_battle_trio,
    df_clean_battles_data_battle_duo,
    df_clean_solo_shd_data_battle,
    df_clean_battles_data_battle
]

battle_frames = [df for df in battle_frames if not df.empty]

if battle_frames:
    general_battles = pd.concat(battle_frames, ignore_index=True)
    general_battles["trophy_change"] = general_battles["trophy_change"].fillna(0).astype(float)
else:
    general_battles = pd.DataFrame()


player_frames = [
    df_clean_battles_data_player,
    df_clean_battles_data_player_solo,
    df_clean_battles_data_player_duo,
    df_clean_battles_data_player_trio,
    df_clean_battles_data_player_duels
]

player_frames = [df for df in player_frames if not df.empty]

if player_frames:
    general_players = pd.concat(player_frames, ignore_index=True)

else:
    general_players = pd.DataFrame()

print(general_battles)
print(general_players)
print(general_battles.drop_duplicates("mode"))
merged_df = general_battles.merge(general_players, how = "inner")
print(merged_df.drop_duplicates("mode"))


# if not general_battles.empty and not general_players.empty:
#     valid_battle_ids = set(general_battles["battle_id"].unique())
#     filtered_general_players = general_players[general_players["battle_id"].isin(valid_battle_ids)].copy()
#
#     # Диагностика отсутствующих battle_id
#     missing_battles = set(general_players["battle_id"]) - valid_battle_ids



engine = create_engine("postgresql://postgres:*******************/bsactual")
metadata = MetaData()
metadata.reflect(bind=engine)
if "battles" not in metadata.tables:
    battles = Table(
        "battles",
        metadata,
        Column("battle_id", Integer, primary_key=True),
        Column("name", String, nullable=False),
        Column("tag", String, nullable=False),
        Column("battle_time", TIMESTAMP, nullable=False),
        Column("mode", String),
        Column("type", String),
        Column("map", String),
        Column("duration", Integer),
        Column("result", String),
        Column("trophy_change", Float)

    )
    metadata.create_all(engine)
else:
    battles = metadata.tables["battles"]

if "players" not in metadata.tables:
    players = Table(
    "players",
    metadata,
    Column ("battle_id", Integer, ForeignKey("battles.battle_id")),
    Column ("star_player", String),
    Column ("player_team", Integer),
    Column ("player_tag",String),
    Column ("player_name", String),
    Column ("player_brawler", String)
    )
    metadata.create_all(engine)
else:
    players = metadata.tables["players"]


with engine.begin() as conn:
    conn.execute(
        insert(battles),
        general_battles.to_dict(orient="records")
    )
    print("Battles вставлены")


with engine.begin() as conn:
    conn.execute(
        insert(players),
        general_players.to_dict(orient="records")
    )
    print("Players вставлены")







# url2 = "https://api.brawlstars.com/v1/events/rotation"
# response2 = requests.get(url2, headers=HEADERS)
#
# if response2.status_code == 200:
#     rotation = response2.json()  # это уже список
#     for event in rotation:
#         print(event)
# else:
#     print("Ошибка при получении данных:", response2.status_code)
#
