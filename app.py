import importlib.util
import json
import sys
from pathlib import Path
import matplotlib.pyplot as plt
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

DATA_DIR = BASE_DIR / "outputs"
DATA_DIR.mkdir(exist_ok=True)

st.set_page_config(page_title="Parallel Grades Dashboard", layout="wide")


def load_module(filename, name):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, BASE_DIR / filename)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


m00 = load_module("00_make_dataset.py", "m00")
m01 = load_module("01_pool_benchmark.py", "m01")
m02 = load_module("02_shared_memory_grades.py", "m02")
m03 = load_module("03_manager_review_list.py", "m03")
m04 = load_module("04_queue_pipeline.py", "m04")
m05 = load_module("05_pipe_control.py", "m05")

if "logs" not in st.session_state:
    st.session_state.logs = []


def log(msg):
    st.session_state.logs.append(msg)


st.title("Parallel Student Grades Processing Dashboard")
st.caption("Tip: On free cloud hosting, 1–2 workers is usually safest to avoid hangs.")

st.sidebar.header("Parallel Experiments")
csv_path = DATA_DIR / "students.csv"
chunk_size = st.sidebar.selectbox("Chunk Size", [5000, 10000, 20000], index=1)
workers = st.sidebar.slider("Workers (Pool)", min_value=1, max_value=4, value=2)

if st.sidebar.button("Load / Generate CSV Dataset"):
    with st.spinner("Generating students.csv..."):
        m00.make_dataset(str(csv_path))
        log(f"Generated {csv_path.name}")

run_01 = st.sidebar.button("01. Speed Benchmark")
run_02 = st.sidebar.button("02. Shared Memory")
run_03 = st.sidebar.button("03. Borderline Review")
run_04 = st.sidebar.button("04. Queue Pipeline")
run_05 = st.sidebar.button("05. Pipe Control (IPC)")
run_all = st.sidebar.button("RUN ALL EXPERIMENTS")

summary_path = DATA_DIR / "benchmark_summary.json"
summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.exists() else None

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Records", "40,000" if csv_path.exists() else "0")
c2.metric("Speedup Ratio", f"{summary['speedup']}x" if summary else "-")
c3.metric("Passed", summary["passed"] if summary else "-")
c4.metric("Quarantined", summary["quarantined_count"] if summary else "-")

status_box = st.empty()

if run_all or run_01:
    status_box.info("Running 01. Speed Benchmark...")
    if not csv_path.exists():
        m00.make_dataset(str(csv_path))
    summary = m01.run_benchmark(
        str(csv_path), chunk_size=chunk_size, workers=workers, out_dir=str(DATA_DIR)
    )
    log(
        f"[01] workers={workers}, chunk={chunk_size} | "
        f"Seq={summary['seq_sec']}s | Par={summary['par_sec']}s | Speedup={summary['speedup']}x"
    )

if run_all or run_02:
    status_box.info("Running 02. Shared Memory...")
    res = m02.run_shared_memory()
    log(f"[02] Grades={res['distribution']} | Invariant={res['invariant_ok']}")

if run_all or run_03:
    status_box.info("Running 03. Borderline Review...")
    flagged = m03.run_manager_review(str(DATA_DIR / "flagged_students.csv"))
    log(f"[03] Flagged count={len(flagged)}")

if run_all or run_04:
    status_box.info("Running 04. Queue Pipeline...")
    res = m04.run_queue_pipeline()
    log(f"[04] Processed={res['count']} | Mean={res['mean']:.2f}")

if run_all or run_05:
    status_box.info("Running 05. Pipe Control...")
    msgs = m05.run_pipe_control()
    log(f"[05] Pipe messages={len(msgs)}")

if run_all or run_01 or run_02 or run_03 or run_04 or run_05:
    status_box.success("Done.")

if summary:
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.bar(["Sequential", "Parallel (Pool)"], [summary["seq_sec"], summary["par_sec"]])
    ax.set_ylabel("Seconds")
    ax.set_title(f"Speedup: {summary['speedup']}x (workers={summary['workers']})")
    st.pyplot(fig)

st.subheader("Live Output Logs")
st.code("\n".join(st.session_state.logs[-30:]) or "No logs yet.")

st.subheader("Saved Artifacts")
for fname in ["students.csv", "flagged_students.csv", "quarantine.csv", "benchmark_summary.json"]:
    fpath = DATA_DIR / fname
    if fpath.exists():
        st.download_button(f"Download {fname}", fpath.read_bytes(), file_name=fname)
