"""attention-guard app | run | train | report [--date YYYY-MM-DD] | demo"""
import argparse
import datetime as dt
import webbrowser
from pathlib import Path

DATA = Path.home() / ".attention_guard"


def write_report(data: Path, date: dt.date | None = None) -> Path:
    """Write the HTML report for one day (default today) and return its path."""
    from .guard import load_model
    from .labels import load as load_labels
    from .report import render
    from .samples import load as load_samples

    date = date or dt.date.today()
    lo = dt.datetime.combine(date, dt.time()).timestamp()
    hi = lo + 86400
    samples = [s for s in load_samples(data / "samples.csv") if lo <= s.ts < hi]
    labels = [x for x in load_labels(data / "labels.csv") if lo <= x[0] < hi]
    out = data / f"report-{date}.html"
    data.mkdir(parents=True, exist_ok=True)
    out.write_text(render(samples, labels, model=load_model(data)), encoding="utf-8")
    return out


def main():
    ap = argparse.ArgumentParser(prog="attention_guard")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("app", help="run in the system tray (the normal way to use it)")
    r = sub.add_parser("run", help="same as app, but in this terminal with live log lines")
    r.add_argument("--keep-titles", action="store_true", help="store full window titles (default: only a hash)")
    r.add_argument("--no-checkins", action="store_true", help="don't ask how focused you are")
    sub.add_parser("train", help="train on your check-in answers")
    rp = sub.add_parser("report", help="write today's HTML report and open it")
    rp.add_argument("--date", default=None)
    sub.add_parser("demo", help="write a report from a generated demo day")
    ap.add_argument("--data", default=str(DATA))
    a = ap.parse_args()
    data = Path(a.data)

    if a.cmd == "app":
        from .tray import main as tray_main

        tray_main(data)
    elif a.cmd == "run":
        from .guard import run

        run(data, keep_titles=a.keep_titles, ask_labels=not a.no_checkins)
    elif a.cmd == "train":
        from .train import train

        train(data)
    elif a.cmd == "demo":
        from .demo import day
        from .report import render

        samples, labels = day()
        data.mkdir(parents=True, exist_ok=True)
        out = data / "demo-report.html"
        out.write_text(render(samples, labels, title="Attention report · demo day", demo=True), encoding="utf-8")
        print(f"report: {out}")
        webbrowser.open(out.as_uri())
    elif a.cmd == "report":
        out = write_report(data, dt.date.fromisoformat(a.date) if a.date else None)
        print(f"report: {out}")
        webbrowser.open(out.as_uri())

if __name__ == "__main__":
    main()
