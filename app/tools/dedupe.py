from urllib.parse import urlparse

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def normalize_url(url: str) -> str:
    p = urlparse(url.strip().lower())
    host = p.netloc[4:] if p.netloc.startswith("www.") else p.netloc
    return f"{host}{p.path.rstrip('/')}"


def _merge_tasks(keep: dict, dup: dict) -> None:
    keep["task_ids"] = sorted(set(keep["task_ids"]) | set(dup["task_ids"]))


def dedupe_sources(sources: list[dict], threshold: float = 0.8) -> list[dict]:
    """Remove duplicate sources: same URL, then near-identical content (TF-IDF cosine)."""
    by_url: dict[str, dict] = {}
    unique: list[dict] = []
    for s in sources:
        key = normalize_url(s["url"])
        if key in by_url:
            _merge_tasks(by_url[key], s)
        else:
            by_url[key] = s
            unique.append(s)

    if len(unique) < 2:
        return unique
    texts = [f"{s['title']} {s['content']}" for s in unique]
    try:
        sim = cosine_similarity(TfidfVectorizer(stop_words="english").fit_transform(texts))
    except ValueError:  # empty vocabulary
        return unique

    kept: list[int] = []
    for i, s in enumerate(unique):
        match = next((j for j in kept if sim[i][j] >= threshold), None)
        if match is None:
            kept.append(i)
        else:
            _merge_tasks(unique[match], s)
    return [unique[i] for i in kept]
