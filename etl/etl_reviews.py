import pandas as pd
import ollama
import os
import re
from tqdm import tqdm  # Progress bar

# --- CONFIGURATION ---
RAW_REVIEWS_PATH = "data/reviews_raw/preprocessed_airline_dataset.csv"
OUTPUT_PATH = "data/processed/reviews_enriched_v2.csv"
MODEL_NAME = "llama3"  # Or 'mistral', 'gemma'
TEST_LIMIT = None  # Set to None to run full dataset, or an integer (e.g., 5) for testing

def clean_text(text):
    """Removes the '✅ Trip Verified |' prefix common in Skytrax reviews."""
    if pd.isna(text): return ""
    return re.sub(r"✅.*\|", "", str(text)).strip()

def extract_metadata_with_ai(review_text):
    """Sends text to Ollama and asks for structured JSON output."""
    if len(review_text) < 20: return "Neutral", "None"
    
    prompt = f"""
    Analyze the following airline review. 
    1. Determine the Sentiment (Positive, Negative, or Neutral).
    2. Extract up to 3 key operational topics (e.g., Food, Delays, Staff, Baggage, Comfort).
    
    Review: "{review_text[:500]}"
    
    Return ONLY a single line in this format:
    Sentiment: [Value] | Topics: [Topic1, Topic2]
    """
    
    try:
        response = ollama.chat(model=MODEL_NAME, messages=[{'role': 'user', 'content': prompt}])
        content = response['message']['content'].strip()
        
        # Simple parsing logic (Robustness for chatty models)
        # We look for the patterns "Sentiment: ..." and "Topics: ..."
        sentiment = "Neutral"
        topics = "General"
        
        if "Sentiment:" in content:
            sentiment = content.split("Sentiment:")[1].split("|")[0].strip()
        if "Topics:" in content:
            topics = content.split("Topics:")[1].strip()
            
        return sentiment, topics
        
    except Exception as e:
        print(f"Error: {e}")
        return "Error", "Error"

def process_reviews():
    print(f"🐢 Loading reviews from {RAW_REVIEWS_PATH}...")
    
    try:
        df = pd.read_csv(RAW_REVIEWS_PATH)
    except FileNotFoundError:
        print(f"❌ File not found! Please download the BA Reviews CSV to {RAW_REVIEWS_PATH}")
        return

    # Basic Cleaning
    # Look for the date column (names vary by dataset version)
    date_col = next((col for col in df.columns if 'date' in col.lower()), None)
    text_col = next((col for col in df.columns if 'content' in col.lower() or 'review' in col.lower()), None)
    
    if not date_col or not text_col:
        print(f"❌ Column mismatch. Found: {df.columns}")
        return

    print("   Cleaning text...")
    df['clean_text'] = df[text_col].apply(clean_text)
    
    # Filter for testing
    if TEST_LIMIT:
        print(f"🧪 TEST MODE: Processing only first {TEST_LIMIT} rows...")
        df = df.head(TEST_LIMIT).copy()
    
    # --- THE AI LOOP ---
    print(f"🧠 Spinning up {MODEL_NAME} for analysis...")
    
    # Use tqdm for a progress bar
    tqdm.pandas()
    df[['ai_sentiment', 'ai_topics']] = df['clean_text'].progress_apply(
        lambda x: pd.Series(extract_metadata_with_ai(x))
    )
    
    # Save
    df.to_csv(OUTPUT_PATH, index=False)
    print(f"✅ Analysis complete. Saved to {OUTPUT_PATH}")
    print("\n--- AI Preview ---")
    print(df[['clean_text', 'ai_sentiment', 'ai_topics']].head())

if __name__ == "__main__":
    process_reviews()