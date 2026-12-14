import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.version import APP_VERSION


release_tag = os.environ.get("GITHUB_REF_NAME", "")
if release_tag.startswith("v") and release_tag[1:] != APP_VERSION:
    raise SystemExit(
        f"Release tag {release_tag} does not match app version {APP_VERSION}."
    )
