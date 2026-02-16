import pandas as pd
import glob
import os

# Point this to your actual folder
file_pattern = "data/ops_raw/*.csv"
files = glob.glob(file_pattern)

if not files:
    print("❌ No files found.")
else:
    # Pick the first file found
    test_file = files[0]
    print(f"🧐 Inspecting: {os.path.basename(test_file)}")
    
    try:
        # Read just the header
        df = pd.read_csv(test_file, encoding='ISO-8859-1', nrows=2)
        print("\n--- FOUND COLUMNS ---")
        for col in df.columns:
            print(f"'{col}'")
    except Exception as e:
        print(f"Error reading file: {e}")