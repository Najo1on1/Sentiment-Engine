import pandas as pd
import glob
import os
import sqlite3

# --- CONFIGURATION ---
RAW_DATA_PATH = "data/ops_raw/*.csv"
DB_PATH = "data/processed/flight_ops.db"
TARGET_AIRLINE = "BRITISH AIRWAYS PLC" 
TARGET_AIRPORT = "HEATHROW"

def clean_column_names(df):
    """Standardizes column names based on 2024 CAA format."""
    # 1. Clean up weird characters in headers (like that ï»¿ BOM)
    df.columns = df.columns.str.replace('[^a-zA-Z0-9_]', '', regex=True)
    
    # 2. Map the specific columns we found to our standard schema
    rename_map = {
        'reporting_period': 'date',
        'reporting_airport': 'airport',
        'origin_destination': 'destination',
        'airline_name': 'airline',
        'number_flights_matched': 'total_flights',
        'average_delay_mins': 'avg_delay_mins',
        'flights_cancelled_percent': 'cancellation_rate'
    }
    
    # Rename and return
    return df.rename(columns=rename_map)

def process_ops_data():
    print(f"🐢 Scanning for files in {RAW_DATA_PATH}...")
    files = glob.glob(RAW_DATA_PATH)
    
    if not files:
        print("❌ No files found! Check data/ops_raw/")
        return

    all_data = []

    for f in files:
        print(f"   Processing {os.path.basename(f)}...")
        try:
            # ISO-8859-1 is standard for these UK Gov files
            df = pd.read_csv(f, encoding='ISO-8859-1')
            df = clean_column_names(df)
            
            # Normalize column names to lowercase for consistency
            df.columns = [c.lower() for c in df.columns]

            # Filter: British Airways @ Heathrow
            # Note: We use .str.contains to be safer against spacing issues
            mask = (
                (df['airline'].astype(str).str.contains("BRITISH AIRWAYS", case=False, na=False)) & 
                (df['airport'].astype(str).str.contains("HEATHROW", case=False, na=False))
            )
            filtered_df = df[mask].copy()
            
            all_data.append(filtered_df)
        except Exception as e:
            print(f"⚠️ Error reading {f}: {e}")

    if not all_data:
        print("❌ No matching data found (Check airline/airport spelling).")
        return

    # Combine all years
    master_df = pd.concat(all_data, ignore_index=True)

    # --- TRANSFORMATION ---
    # Convert date
    # Force Pandas to read the 'date' column as a Year format (YYYY)
    master_df['date'] = pd.to_datetime(master_df['date'], format='%Y', errors='coerce')
    
    # Create Route ID (LHR -> DESTINATION)
    # We take the first 3 letters of destination as a rough code (e.g., DUB, PAR)
    master_df['route_id'] = "LHR-" + master_df['destination'].str.upper().str[:3]

    # Select columns - using the NEW names we mapped
    cols_to_keep = ['date', 'route_id', 'total_flights', 'avg_delay_mins', 'cancellation_rate']
    
    # Ensure columns exist before selecting
    available_cols = [c for c in cols_to_keep if c in master_df.columns]
    final_df = master_df[available_cols].copy()
    
    # Numeric cleanup
    final_df['avg_delay_mins'] = pd.to_numeric(final_df['avg_delay_mins'], errors='coerce').fillna(0)
    final_df['cancellation_rate'] = pd.to_numeric(final_df['cancellation_rate'], errors='coerce').fillna(0)

    print(f"✅ Processed {len(final_df)} flight records.")

    # --- LOAD TO SQL ---
    conn = sqlite3.connect(DB_PATH)
    final_df.to_sql("ops_metrics", conn, if_exists="replace", index=False)
    conn.close()
    print(f"💾 Saved to SQL Database: {DB_PATH}")

    print("\n--- Data Preview ---")
    print(final_df.head())

if __name__ == "__main__":
    process_ops_data()