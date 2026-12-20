"""Copy just public assets to an empty directory for static hosting."""
import shutil
import sys
from pathlib import Path


def build(destination: Path):
    source = Path(__file__).resolve().parents[1] / "src/api/static"
    if destination.exists() and any(destination.iterdir()):
        raise ValueError("Use an empty destination")
    destination.mkdir(parents=True, exist_ok=True)
    for asset in source.iterdir():
        if asset.suffix == ".html":
            html = asset.read_text().replace('"/static/', '"./')
            html = html.replace('<script src="./api.js"', '<script data-api="https://finagent-2-0.onrender.com/api/" src="./api.js"')
            (destination / asset.name).write_text(html)
        elif asset.name == "issuers.json" or asset.suffix in {".js", ".css", ".woff2", ".svg", ".md", ".txt"}:
            shutil.copy(asset, destination)
    shutil.copytree(source / "demo", destination / "demo")
    (destination / ".nojekyll").touch()


if __name__ == "__main__":
    build(Path(sys.argv[1]))
