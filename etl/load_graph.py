import pandas as pd
from neo4j import GraphDatabase
import ast  # To parse the string representation of lists if needed

# --- CONFIG ---
URI = "bolt://localhost:7687"
AUTH = ("neo4j", "password")
CSV_PATH = "reviews_safe.csv"

# Cypher Queries
CLEAR_DB = "MATCH (n) DETACH DELETE n"

CREATE_CONSTRAINTS = [
    "CREATE CONSTRAINT IF NOT EXISTS FOR (p:Passenger) REQUIRE p.id IS UNIQUE",
    "CREATE CONSTRAINT IF NOT EXISTS FOR (t:Topic) REQUIRE t.name IS UNIQUE",
    "CREATE CONSTRAINT IF NOT EXISTS FOR (s:Sentiment) REQUIRE s.level IS UNIQUE"
]

LOAD_QUERY = """
MERGE (p:Passenger {id: $review_id})
SET p.date = $date,
    p.rating = $rating,
    p.verified = $verified

MERGE (s:Sentiment {level: $sentiment})
MERGE (p)-[:FELT]->(s)

WITH p, $topics AS topic_list
UNWIND topic_list AS topic_name
    MERGE (t:Topic {name: topic_name})
    MERGE (p)-[:DISCUSSED]->(t)
"""

def clean_topics(topic_str):
    """Parses 'Food, Staff' string into a real Python list ['Food', 'Staff']."""
    if pd.isna(topic_str) or topic_str == "None":
        return []
    # Remove brackets if they exist and split by comma
    clean = str(topic_str).replace('[', '').replace(']', '').replace("'", "")
    return [t.strip() for t in clean.split(',') if t.strip()]

def load_data():
    print(f"🐢 Connecting to Neo4j at {URI}...")
    driver = GraphDatabase.driver(URI, auth=AUTH)
    
    print(f"📖 Reading {CSV_PATH}...")
    try:
        df = pd.read_csv(CSV_PATH)
        # Ensure we have an ID for each passenger (using index if no ID exists)
        df['review_id'] = df.index
    except FileNotFoundError:
        print("❌ CSV not found! Did you run etl_reviews.py?")
        return

    with driver.session() as session:
        print("🧹 Clearing old graph data (starting fresh)...")
        session.run(CLEAR_DB)
        
        print("🔒 Creating constraints...")
        for q in CREATE_CONSTRAINTS:
            session.run(q)

        print(f"🚀 Loading {len(df)} reviews into the Graph...")
        
        count = 0
        for _, row in df.iterrows():
            # Prepare data for Cypher
            topics = clean_topics(row.get('ai_topics', ''))
            sentiment = row.get('ai_sentiment', 'Neutral')
            
            # Run the query
            session.run(LOAD_QUERY, 
                        review_id=row['review_id'],
                        date=str(row.get('date', '2023-01-01')),
                        rating=row.get('rating', 0),
                        verified=bool(row.get('verified', False)),
                        sentiment=sentiment,
                        topics=topics
            )
            count += 1
            if count % 100 == 0:
                print(f"   Processed {count}...")

    driver.close()
    print("✅ Graph Load Complete!")

if __name__ == "__main__":
    load_data()