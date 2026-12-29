"""One local GPU job at a time. Charge startup and interrupted work."""

import json
import sys
import subprocess
import time
import msvcrt
import os
import psutil
from pathlib import Path
from saxonfootprints.acquisition import digest

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "runs"
STATE = RUN / "STATE.json"
STOP = RUN / "STOP"


def save(path, data):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf8") as f:
        json.dump(data, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    for delay in (0.25, 1, None):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if delay is None:
                raise
            time.sleep(delay)


LEDGER = RUN / "ledger.json"


def start(name, epochs):
    if (
        name not in ("pilot", "E1", "E2", "E1_43", "E2_43", "E1_44", "E2_44")
        or not 1 <= epochs <= 40
    ):
        raise ValueError(name)
    state = (
        json.loads(STATE.read_text())
        if STATE.exists()
        else {"deadline": time.time() + 43200}
    )
    history = json.loads(LEDGER.read_text()) if LEDGER.exists() else []
    if history and history[-1]["status"] == "running":
        old = history[-1]
        if psutil.pid_exists(old["pid"]):
            process = psutil.Process(old["pid"])
            if process.create_time() == old["created"] and process.exe() == old["exe"]:
                raise RuntimeError("Existing job still active")
        old.update(
            status="interrupted",
            elapsed=min(old["allowance"], time.time() - old["start"]),
        )
        save(LEDGER, history)
    spent = sum(r["elapsed"] for r in history)
    allowance = min(43200 - spent, state["deadline"] - time.time())
    if STOP.exists() or allowance < 60:
        raise RuntimeError("Stopped or out of time")
    folder = RUN / name
    folder.mkdir(exist_ok=True)
    checkpoint = folder / "last.pt"
    log = folder / "train.log"
    if (folder / "complete.json").exists():
        raise RuntimeError("Run already complete")
    if checkpoint.exists():
        previous = next(r for r in reversed(history) if r["name"] == name)
        if previous.get("hash") != digest(checkpoint):
            raise RuntimeError("Check interrupted checkpoint")
    args = [sys.executable, "-m", "saxonfootprints.train", name, str(epochs)]
    start = time.monotonic()
    with log.open("ab") as output:
        p = subprocess.Popen(
            args,
            stdout=output,
            stderr=subprocess.STDOUT,
            env=os.environ | {"TRAIN_UNTIL": str(time.time() + allowance - 10)},
        )
        process = psutil.Process(p.pid)
        entry = dict(
            name=name,
            start=time.time(),
            created=process.create_time(),
            exe=process.exe(),
            pid=p.pid,
            command=args,
            log=str(log),
            checkpoint=str(checkpoint),
            status="running",
            allowance=allowance,
        )
        history.append(entry)
        cancel = None
        while True:
            elapsed = time.monotonic() - start
            if STOP.exists() and not cancel:
                cancel = time.monotonic()
            if elapsed >= allowance - 2 or (cancel and time.monotonic() - cancel > 20):
                if p.poll() is None:
                    for child in process.children(recursive=True):
                        child.terminate()
                    p.kill()
                    p.wait()
            entry.update(elapsed=elapsed, heartbeat=time.time())
            if checkpoint.exists() and entry.get("mtime") != checkpoint.stat().st_mtime:
                entry.update(mtime=checkpoint.stat().st_mtime, hash=digest(checkpoint))
            if p.poll() is not None:
                entry.update(
                    code=p.returncode,
                    status="complete"
                    if p.returncode == 0 and (folder / "complete.json").exists()
                    else "interrupted",
                )
            save(LEDGER, history)
            if entry["status"] != "running":
                break
            time.sleep(2)
    if entry["status"] != "complete":
        raise RuntimeError("See " + str(log))


if __name__ == "__main__":
    os.chdir(ROOT)
    RUN.mkdir(exist_ok=True)
    with (RUN / "gpu.lock").open("a+b") as lock:
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        start(sys.argv[1], int(sys.argv[2]))
