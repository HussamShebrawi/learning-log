from pathlib import Path
import sys
import sqlite3
import pandas as pd

here = Path(__file__).parent
csv_path = here / "sample_students.csv"
db_path = here / "s31_students.db"

df = pd.read_csv(csv_path)
input_rows = len(df)

age_before = df["age"]
age_after = pd.to_numeric(age_before, errors="coerce")
coercion_failures = int(age_before.notna().sum() - age_after.notna().sum())
df["age"] = age_after

required_cols = ["student_id", "name", "major", "age", "grade"]
missing_cols = [c for c in required_cols if c not in df.columns]
if missing_cols:
    print("missing_columns:", missing_cols)
    sys.exit(1)

reasons = []
for idx, row in df.iterrows():
    row_reasons = []
    if df["student_id"].duplicated().iloc[idx]:
        row_reasons.append("duplicate student_id")
    if not (0 <= row["grade"] <= 100):
        row_reasons.append(f"grade out of range: {row['grade']}")
    if pd.isna(row["name"]) or row["name"] == "":
        row_reasons.append("missing name")
    if pd.isna(row["major"]) or row["major"] == "":
        row_reasons.append("missing major")
    if pd.isna(row["grade"]) or row["grade"] == "":
        row_reasons.append("missing grade")
    reasons.append(row_reasons)

valid_rows = []
rejected = []
for idx, row in df.iterrows():
    if reasons[idx]:
        rejected.append((row["student_id"], reasons[idx]))
    else:
        valid_rows.append(row)

conn = sqlite3.connect(db_path)
cur = conn.cursor()
cur.execute("DROP TABLE IF EXISTS s31_students")
cur.execute("""
CREATE TABLE s31_students (
    student_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    major TEXT NOT NULL,
    age INTEGER,
    grade REAL NOT NULL CHECK (grade >= 0 AND grade <= 100)
)
""")

for row in valid_rows:
    cur.execute(
        "INSERT INTO s31_students (student_id, name, major, age, grade) VALUES (?, ?, ?, ?, ?)",
        (
            int(row["student_id"]),
            row["name"],
            row["major"],
            None if pd.isna(row["age"]) else int(row["age"]),
            float(row["grade"]),
        ),
    )

conn.commit()

cur.execute("SELECT COUNT(*) FROM s31_students")
loaded_count = cur.fetchone()[0]

cur.execute("SELECT AVG(grade) FROM s31_students")
avg_grade = cur.fetchone()[0]

cur.execute("SELECT COUNT(*) FROM s31_students WHERE age IS NULL")
null_age_rows = cur.fetchone()[0]

conn.close()

print("input_rows:", input_rows)
print("coercion_failures:", coercion_failures)
print("valid_rows:", len(valid_rows))
print("rejected_rows:", len(rejected))
for sid, rs in rejected:
    print(f"rejected student_id={sid}: {', '.join(rs)}")
print("loaded_rows:", loaded_count)
print("avg_grade:", round(avg_grade, 2))
print("null_age_rows:", null_age_rows)
