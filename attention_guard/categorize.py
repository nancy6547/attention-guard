"""Sort what's on screen into categories, from the app name and window title.

Browsers put the site in the window title ("Shorts - YouTube - Google Chrome"),
so the title tells us *what* you're looking at, not just *which app* is open.
Rules are plain keyword lists so you can edit them for your own habits.
"""
from __future__ import annotations

import re

# Checked in order: the first category with a matching keyword wins.
DEFAULT_RULES: dict[str, list[str]] = {
    "video": ["youtube", "netflix", "prime video", "hotstar", "twitch", "shorts", "jiocinema", "crunchyroll"],
    "social": ["instagram", "facebook", "twitter", "x.com", "/ x", "reddit", "snapchat", "tiktok", "threads", "pinterest", "linkedin feed"],
    "chat": ["whatsapp", "telegram", "discord", "slack", "messenger", "teams"],
    "news": ["news", "times of india", "ndtv", "bbc", "cnn", "inshorts", "hacker news"],
    "shopping": ["amazon", "flipkart", "myntra", "meesho", "ajio", "nykaa", "swiggy", "zomato"],
    "work": [
        "visual studio code", "code.exe", "pycharm", "intellij", "android studio", "cursor", "terminal", "powershell",
        "cmd.exe", "windowsterminal", "jupyter", "colab", "github", "stack overflow", "stackoverflow", "leetcode",
        "codeforces", "docs.google", "notion", "overleaf", "word", "excel", "claude", "chatgpt", "localhost",
        "documentation", "docs", "pdf",
    ],
}
DISTRACTING = {"video", "social", "news", "shopping"}


def categorize(app: str, title: str, rules: dict[str, list[str]] | None = None) -> str:
    """Return the first category whose keyword appears in the app name or window title."""
    text = f"{app} {title}".lower()
    for category, words in (rules or DEFAULT_RULES).items():
        if any(w in text for w in words):
            return category
    return "other"


_URL = re.compile(r"https?://([^/\s]+)")


def site_from_title(title: str) -> str | None:
    """Best-effort site name from a browser title: 'Shorts - YouTube - Google Chrome' -> 'YouTube'."""
    m = _URL.search(title)
    if m:
        return m.group(1).removeprefix("www.")
    parts = [p.strip() for p in re.split(r" [-–|] ", title) if p.strip()]
    browsers = ("google chrome", "microsoft edge", "mozilla firefox", "brave", "opera", "arc")
    if len(parts) >= 2 and parts[-1].lower() in browsers:
        return parts[-2]
    return None
