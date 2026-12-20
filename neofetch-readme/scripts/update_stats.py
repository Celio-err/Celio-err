"""Fill the GitHub Stats lines of assets/celio-neofetch.svg with live numbers.

Runs inside GitHub Actions with the built-in GITHUB_TOKEN (see
.github/workflows/update-stats.yml). Only public data is read.
"""
import json
import os
import re
import urllib.request

LOGIN = "Celio-err"
SVG_PATH = "assets/celio-neofetch.svg"

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false, first: 100) {
      totalCount
      nodes { stargazerCount }
    }
    contributionsCollection { totalCommitContributions }
  }
}
"""


def fetch_stats(token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        user = json.load(r)["data"]["user"]
    repos = user["repositories"]
    return {
        "repos": repos["totalCount"],
        "stars": sum(n["stargazerCount"] for n in repos["nodes"]),
        "commits": user["contributionsCollection"]["totalCommitContributions"],
        "followers": user["followers"]["totalCount"],
    }


def apply_stats(svg, stats):
    for key, value in stats.items():
        pattern = rf'(<text[^>]*id="stat-{key}"[^>]*>)[^<]*(</text>)'
        svg, n = re.subn(pattern, rf"\g<1>{value:,}\g<2>", svg)
        if n != 1:
            raise SystemExit(f"stat-{key} not found exactly once in {SVG_PATH}")
    return svg


if __name__ == "__main__":
    stats = fetch_stats(os.environ["GITHUB_TOKEN"])
    with open(SVG_PATH, encoding="utf-8") as f:
        svg = f.read()
    with open(SVG_PATH, "w", encoding="utf-8") as f:
        f.write(apply_stats(svg, stats))
    print("Updated:", stats)
