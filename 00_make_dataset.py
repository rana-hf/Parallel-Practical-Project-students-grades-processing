import csv
import random
from pathlib import Path


def make_dataset(out_path="students.csv", total_rows=40_000):
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rng = random.Random(42)

    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["student_id", "s1", "s2", "s3", "s4", "s5"])

        for student_id in range(1, total_rows + 1):
            scores = [rng.randint(0, 100) for _ in range(5)]
            if student_id in (108, 402, 999):
                scores[0] = 120
            writer.writerow([student_id, *scores])

    return str(path)


def main():
    saved = make_dataset("students.csv")
    print(f"Saved {saved} with 40,000 rows (including 3 out-of-range records).")


if __name__ == "__main__":
    main()