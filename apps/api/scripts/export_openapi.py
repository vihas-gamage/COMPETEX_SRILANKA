import json
import sys
from pathlib import Path

API_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = API_DIR.parents[1]
for p in (str(API_DIR), str(REPO_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.main import app  # noqa: E402

out_path = REPO_ROOT / "packages" / "api-client" / "openapi.json"
out_path.parent.mkdir(parents=True, exist_ok=True)
out_path.write_text(json.dumps(app.openapi(), indent=2), encoding="utf-8")
print(f"Exported OpenAPI schema to {out_path} ({len(app.openapi().get('paths', {}))} paths)")
