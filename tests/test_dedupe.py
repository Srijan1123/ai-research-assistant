from app.tools.dedupe import dedupe_sources, normalize_url


def src(url, title, content, tid=1):
    return {"url": url, "title": title, "content": content, "task_ids": [tid]}


def test_normalize_url():
    assert normalize_url("https://www.Example.com/a/") == normalize_url("http://example.com/a")


def test_same_url_removed_and_tasks_merged():
    out = dedupe_sources([src("https://a.com/x", "A", "alpha beta", 1),
                          src("https://www.a.com/x/", "A", "alpha beta", 2)])
    assert len(out) == 1 and out[0]["task_ids"] == [1, 2]


def test_near_duplicate_content_removed():
    text = "Quantum computers threaten RSA encryption by running Shor's algorithm efficiently."
    out = dedupe_sources([src("https://a.com/1", "Quantum RSA", text),
                          src("https://b.com/2", "Quantum RSA", text + " Indeed.")])
    assert len(out) == 1


def test_distinct_sources_kept():
    out = dedupe_sources([src("https://a.com/1", "Cats", "Cats are small domestic mammals that purr."),
                          src("https://b.com/2", "Rockets", "Rockets burn propellant to reach orbit.")])
    assert len(out) == 2
