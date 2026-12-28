import csv
import multiprocessing as mp
from pathlib import Path


def flag_review_students(records, review_list):
    for student_id, avg in records:
        if 48 <= avg < 50:
            review_list.append((student_id, avg, "BORDERLINE"))
        elif avg < 48:
            review_list.append((student_id, avg, "FAIL"))


def run_manager_review(out_csv="flagged_students.csv"):
    batch_1 = [(101, 82), (102, 44), (103, 90)]
    batch_2 = [(104, 49), (105, 75), (106, 31)]

    with mp.Manager() as manager:
        review_list = manager.list()
        p1 = mp.Process(target=flag_review_students, args=(batch_1, review_list))
        p2 = mp.Process(target=flag_review_students, args=(batch_2, review_list))
        p1.start()
        p2.start()
        p1.join()
        p2.join()
        flagged = list(review_list)

    out_path = Path(out_csv)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["student_id", "avg", "status"])
        writer.writerows(flagged)

    return flagged


if __name__ == "__main__":
    flagged = run_manager_review()
    print("Flagged records:", flagged)
    print("Saved flagged_students.csv")