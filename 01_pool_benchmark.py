import csv
import json
import multiprocessing as mp
import time
from multiprocessing import cpu_count
from pathlib import Path


def load_students(csv_path="students.csv", quarantine_path="quarantine.csv"):
    valid = []
    quarantined = []

    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            sid = int(row["student_id"])
            scores = [int(row[f"s{i}"]) for i in range(1, 6)]
            if all(0 <= s <= 100 for s in scores):
                valid.append((sid, scores))
            else:
                quarantined.append((sid, scores, "score_out_of_range"))

    q_path = Path(quarantine_path)
    q_path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["student_id,reason,scores"] + [
        f'{sid},{reason},"{scores}"' for sid, scores, reason in quarantined
    ]
    q_path.write_text("\n".join(lines), encoding="utf-8")
    return valid, quarantined


def process_chunk(chunk):
    passed = 0
    total_avg = 0.0
    for _, scores in chunk:
        avg = sum(scores) / len(scores)
        total_avg += avg
        if avg >= 50:
            passed += 1
    return len(chunk), passed, total_avg


def run_benchmark(csv_path="students.csv", chunk_size=10_000, workers=None, out_dir="."):
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    valid_students, quarantined = load_students(csv_path, out_path / "quarantine.csv")
    chunks = [
        valid_students[i : i + chunk_size]
        for i in range(0, len(valid_students), chunk_size)
    ]
    workers = workers or cpu_count() or 2

    t0 = time.perf_counter()
    _ = [process_chunk(c) for c in chunks]
    seq_time = time.perf_counter() - t0

    try:
        ctx = mp.get_context("fork")
    except ValueError:
        ctx = mp.get_context()

    t1 = time.perf_counter()
    with ctx.Pool(workers) as pool:
        par_results = pool.map(process_chunk, chunks)
    par_time = time.perf_counter() - t1

    total_valid = sum(r[0] for r in par_results)
    total_passed = sum(r[1] for r in par_results)
    overall_avg = (sum(r[2] for r in par_results) / total_valid) if total_valid else 0.0
    speedup = (seq_time / par_time) if par_time > 0 else 0.0

    summary = {
        "workers": workers,
        "valid_students": total_valid,
        "quarantined_count": len(quarantined),
        "passed": total_passed,
        "overall_avg": round(overall_avg, 2),
        "seq_sec": round(seq_time, 4),
        "par_sec": round(par_time, 4),
        "speedup": round(speedup, 2),
    }
    (out_path / "benchmark_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return summary


if __name__ == "__main__":
    s = run_benchmark()
    print(
        f"Workers: {s['workers']} | Valid: {s['valid_students']} | "
        f"Quarantined: {s['quarantined_count']} | Passed: {s['passed']} | Avg: {s['overall_avg']:.2f}"
    )
    print(
        f"Sequential: {s['seq_sec']:.3f}s | Parallel: {s['par_sec']:.3f}s | Speedup: {s['speedup']:.2f}x"
    )
