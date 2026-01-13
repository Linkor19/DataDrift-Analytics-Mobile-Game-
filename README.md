# Competitive Match Analytics & ETL Pipeline

This project is a high-performance data pipeline (ETL) designed to extract, transform, and load competitive match data from a popular mobile MOBA. The system tracks top-tier players, processes diverse game modes, and stores structured history in a PostgreSQL database for meta-analysis.

## 🚀 Key Features

* **Automated Scraper:** Fetches top-ranking players by country code.
* **Deep Log Processing:** Specifically handles various match types (3v3, Solo/Duo survival, 1v1 Duels).
* **Data Normalization:** Flattens nested JSON API responses into clean, relational DataFrames using Pandas.
* **SQLAlchemy Integration:** Automatic schema management and efficient batch insertion into PostgreSQL.
* **Analytical Ready:** Designed to work with complex SQL queries to find winning team compositions and character win rates.

## 🛠 Prerequisites

Ensure you have Python 3.9+ and PostgreSQL installed. Then, install the required dependencies:

```bash
pip install pandas sqlalchemy psycopg2-binary requests
```

---

## ⚙️ Configuration & Setup

### 1. API Key Access
The script requires an official API token to communicate with the game servers.
1.  Register an account on the **Official Developer Portal**.
2.  Go to **"My Account"** and create a **New Key**.
3.  Provide your IP address (the portal usually detects it for you).
4.  Copy the token and paste it into the `HEADERS` variable in your script:
    `HEADERS = {"Authorization": "Bearer <YOUR_TOKEN_HERE>"}`

### 2. Database Creation
You need to create a local database before running the script. You can do this via terminal or pgAdmin:

```sql
CREATE DATABASE bsactual;
```

The script will automatically create the `battles` and `players` tables on its first run using the following connection string format:
`engine = create_engine("postgresql://user:password@localhost:5432/bsactual")`

---

## 📊 Usage

Simply run the main Python script to start the ingestion process:

```bash
python main.py
```

The script will:
1.  Fetch the top 50 players from the selected region (e.g., "UA").
2.  Check the database for the last recorded match to avoid duplicates.
3.  Download and process new battle logs.
4.  Commit the data to your PostgreSQL instance.

---

## 📈 Analytics Examples (SQL)

Once your database is populated, you can run advanced queries.

### Character Win Rate (3v3)
Find which characters are currently dominating the meta:

```sql
SELECT player_brawler, 
       SUM(final_result)::float / COUNT(*) AS win_rate, 
       COUNT(*) AS games_played
FROM (
    SELECT player_brawler,
           CASE
               WHEN (result = 'victory' OR trophy_change > 0) AND player_team = 1 THEN 1
               WHEN (result = 'defeat' OR trophy_change < 0) AND player_team <> 1 THEN 1
               ELSE 0
           END AS final_result
    FROM battles A
    INNER JOIN players B ON A.battle_id = B.battle_id
    WHERE mode NOT IN ('trioShowdown', 'duels', 'soloShowdown', 'duoShowdown')
) Q
GROUP BY player_brawler
ORDER BY win_rate DESC;
```

### Best Team Compositions
Identify character trios with the highest synergy on specific maps:
*(Full query available in the project SQL source).*

---
*Disclaimer: This project is an independent analytics tool for research purposes and is not affiliated with the game's developer.*
