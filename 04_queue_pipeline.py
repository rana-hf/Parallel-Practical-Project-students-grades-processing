import multiprocessing as mp


def producer_scores(students, q):
    for student_id, scores in students:
        avg = sum(scores) / len(scores)
        q.put((student_id, round(avg, 2)))
    q.put(None)


def consumer_summary(q, out_dict):
    results = []
    while True:
        item = q.get()
        if item is None:
            break
        results.append(item)

    avgs = [r[1] for r in results]
    out_dict["count"] = len(results)
    out_dict["min"] = min(avgs) if avgs else 0.0
    out_dict["max"] = max(avgs) if avgs else 0.0
    out_dict["mean"] = (sum(avgs) / len(avgs)) if avgs else 0.0
    out_dict["sample"] = results[:5]


def run_queue_pipeline(n_students=20):
    students = [(i, [60 + (i % 35), 70, 80]) for i in range(1, n_students + 1)]
    q = mp.Queue()

    with mp.Manager() as manager:
        out_dict = manager.dict()
        p_prod = mp.Process(target=producer_scores, args=(students, q))
        p_cons = mp.Process(target=consumer_summary, args=(q, out_dict))

        p_prod.start()
        p_cons.start()
        p_prod.join()
        p_cons.join()

        return dict(out_dict)


if __name__ == "__main__":
    res = run_queue_pipeline()
    print("Processed count:", res["count"])
    print(f"Min avg: {res['min']:.2f} | Max avg: {res['max']:.2f} | Mean: {res['mean']:.2f}")
    print("Sample results:", res["sample"])