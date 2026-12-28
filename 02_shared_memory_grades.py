import multiprocessing as mp


def grade_worker(scores_chunk, grade_counts, passed_count):
    local_counts = [0, 0, 0, 0, 0]
    local_passed = 0

    for avg in scores_chunk:
        if avg >= 90:
            local_counts[0] += 1
            local_passed += 1
        elif avg >= 80:
            local_counts[1] += 1
            local_passed += 1
        elif avg >= 70:
            local_counts[2] += 1
            local_passed += 1
        elif avg >= 50:
            local_counts[3] += 1
            local_passed += 1
        else:
            local_counts[4] += 1

    with grade_counts.get_lock():
        for i in range(5):
            grade_counts[i] += local_counts[i]

    with passed_count.get_lock():
        passed_count.value += local_passed


def run_shared_memory(averages=None):
    if averages is None:
        averages = [95, 84, 72, 61, 40, 88, 53, 91, 35, 77, 66, 49]

    mid = len(averages) // 2
    grade_counts = mp.Array("i", 5)
    passed_count = mp.Value("i", 0)

    p1 = mp.Process(target=grade_worker, args=(averages[:mid], grade_counts, passed_count))
    p2 = mp.Process(target=grade_worker, args=(averages[mid:], grade_counts, passed_count))

    p1.start()
    p2.start()
    p1.join()
    p2.join()

    labels = ["A", "B", "C", "D", "F"]
    dist = dict(zip(labels, grade_counts))
    total_from_grades = sum(grade_counts)
    failed_count = len(averages) - passed_count.value

    return {
        "distribution": dist,
        "passed": passed_count.value,
        "failed": failed_count,
        "invariant_ok": total_from_grades == len(averages),
    }


if __name__ == "__main__":
    res = run_shared_memory()
    print("Grade distribution:", res["distribution"])
    print("Total passed:", res["passed"], "| Failed:", res["failed"])
    print("Invariant check:", "PASSED" if res["invariant_ok"] else "FAILED")