from pathlib import Path

import card
import info
import stats

ROOT = Path(__file__).parent.parent
ASSETS = ROOT / "assets"
README = f"""<a href="https://github.com/{info.LOGIN}">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/dark.svg">
    <img alt="Yahya Mateen, founder of NY Logit: languages, tools, contact and GitHub stats" src="assets/light.svg">
  </picture>
</a>
"""


def main():
    data = stats.fetch(info.LOGIN)
    rows = (ASSETS / "art.txt").read_text().rstrip("\n").split("\n")
    for theme in info.THEMES:
        (ASSETS / f"{theme}.svg").write_text(card.render(theme, rows, data))
    (ROOT / "README.md").write_text(README)
    print("Built assets/dark.svg, assets/light.svg and README.md")


if __name__ == "__main__":
    main()
