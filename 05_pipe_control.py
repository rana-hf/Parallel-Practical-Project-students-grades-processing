import multiprocessing as mp
import time


def monitor_worker(conn, batches):
    for batch_id, count in batches:
        time.sleep(0.05)
        conn.send(f"BATCH_{batch_id}_DONE:{count}")
        ack = conn.recv()
        print("Monitor got:", ack)
    conn.send("DONE")
    conn.close()


def logger_worker(conn, log_list):
    while True:
        msg = conn.recv()
        log_list.append(f"Logger received: {msg}")
        print("Logger received:", msg)
        if msg == "DONE":
            break
        ack = f"ACK_{msg}"
        log_list.append(f"Monitor got: {ack}")
        conn.send(ack)
    conn.close()


def run_pipe_control(batches=None):
    if batches is None:
        batches = [(1, 500), (2, 500), (3, 500)]

    parent_conn, child_conn = mp.Pipe()
    with mp.Manager() as manager:
        log_list = manager.list()
        p_mon = mp.Process(target=monitor_worker, args=(child_conn, batches))
        p_log = mp.Process(target=logger_worker, args=(parent_conn, log_list))

        p_mon.start()
        p_log.start()
        p_mon.join()
        p_log.join()
        return list(log_list)


if __name__ == "__main__":
    run_pipe_control()