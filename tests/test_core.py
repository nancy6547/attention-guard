import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from attention_guard import features as F  # noqa: E402
from attention_guard.categorize import categorize, site_from_title  # noqa: E402
from attention_guard.demo import day  # noqa: E402
from attention_guard.labels import append as save_label  # noqa: E402
from attention_guard.report import render, streaks  # noqa: E402
from attention_guard.samples import Sample, append as save_samples, hash_title, load as load_samples  # noqa: E402


def s(ts, app="Code.exe", cat="work", site="", keys=5, scrolls=0, sec=2.0):
    return Sample(ts, app, cat, site, "", keys, 0, scrolls, sec)


def test_categorize_uses_window_title():
    assert categorize("chrome.exe", "Shorts - YouTube - Google Chrome") == "video"
    assert categorize("chrome.exe", "nancy6547/junban - GitHub - Google Chrome") == "work"
    assert categorize("Code.exe", "app.py - Visual Studio Code") == "work"
    assert categorize("notepad.exe", "groceries") == "other"


def test_site_from_title():
    assert site_from_title("Shorts - YouTube - Google Chrome") == "YouTube"
    assert site_from_title("Reading https://www.example.com/page") == "example.com"
    assert site_from_title("untitled") is None


def test_titles_are_hashed_and_short():
    assert len(hash_title("Bank statement - Chrome")) == 12


def test_features_count_switches_inside_one_browser():
    win = [s(i * 2, "chrome.exe", "work", "GitHub") for i in range(10)] + [s(20 + i * 2, "chrome.exe", "video", "YouTube", keys=0, scrolls=5) for i in range(10)]
    f = F.compute(win)
    assert f["distinct_apps"] == 2 and f["switches_per_min"] > 0
    assert 0.45 < f["distracting_share"] < 0.55
    assert f["scroll_to_key"] > 0


def test_rule_score_orders_states():
    focused = F.compute([s(i * 2) for i in range(30)])
    scrolling = F.compute([s(i * 2, "chrome.exe", "social", "Instagram", keys=0, scrolls=8) for i in range(30)])
    assert F.rule_score(scrolling) > F.rule_score(focused)


def test_too_little_data_returns_none():
    assert F.compute([s(0), s(2)]) is None


def test_samples_roundtrip(tmp_path):
    p = tmp_path / "samples.csv"
    save_samples(p, [s(1.0), s(3.0, "chrome.exe", "video", "YouTube")])
    loaded = load_samples(p)
    assert [x.site for x in loaded] == ["", "YouTube"]


def test_streaks_allow_short_interruptions():
    seq = [s(i * 2) for i in range(60)] + [s(120 + i * 2, cat="video") for i in range(10)] + [s(140 + i * 2) for i in range(30)]
    assert len(streaks(seq, gap=120)) == 1


def test_training_on_generated_days(tmp_path):
    from attention_guard.train import train

    samples, labels = [], []
    for i in range(6):
        import datetime as dt

        d_s, d_l = day(seed=i, date=dt.date(2026, 10, 1 + i))
        samples += d_s
        labels += d_l
    save_samples(tmp_path / "samples.csv", samples)
    for ts, lab in labels:
        save_label(tmp_path / "labels.csv", ts, lab)
    metrics = train(tmp_path, log=lambda *_: None)
    assert metrics is not None and metrics["test"] > 0
    assert (tmp_path / "model.joblib").exists()


def test_report_renders_demo_day():
    samples, labels = day()
    html = render(samples, labels, demo=True)
    assert "demo data" in html and "<svg" in html and "Where the time went" in html
