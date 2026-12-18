
"""GestureGroove dataset checker.

Counts how many samples are available for each gesture.
"""

import csv
import os
from collections import Counter

# Project paths
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_FILE = os.path.join(PROJECT_DIR, "data", "gestures.csv")

# Count samples
with open(CSV_FILE, newline="") as file:
    reader = csv.DictReader(file)
    counts = Counter(row["label"] for row in reader)

# Display counts
gestures = ["open_palm", "thumbs_up", "peace", "fist", "none"]

print("\nSamples per gesture:\n")

for gesture in gestures:
    print(f"{gesture}: {counts[gesture]}")

print("\nTotal samples:", sum(counts.values()))
