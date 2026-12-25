import json
import shutil
import sys
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit


if len(sys.argv) != 5:
    raise SystemExit(
        "Usage: prepare-r2-deployment.py PUBLIC_DIR UPLOAD_DIR PAGES_DIR R2_PUBLIC_BASE_URL"
    )

public_dir = Path(sys.argv[1]).resolve()
upload_dir = Path(sys.argv[2]).resolve()
pages_dir = Path(sys.argv[3]).resolve()
public_base_url = sys.argv[4].rstrip("/")
base_parts = urlsplit(public_base_url)

if base_parts.scheme != "https" or not base_parts.netloc or base_parts.query or base_parts.fragment:
    raise SystemExit("R2_PUBLIC_BASE_URL must be an HTTPS base URL without query or fragment.")
if upload_dir.exists() or pages_dir.exists():
    raise SystemExit("Upload and Pages staging directories must not already exist.")

manifest_path = public_dir / "library.json"
catalog = json.loads(manifest_path.read_text(encoding="utf-8"))
if not isinstance(catalog, list) or not catalog:
    raise SystemExit("public/library.json must contain at least one chapter.")

upload_files = {}


def route_chapter_asset(value: str, description: str) -> str:
    url = urlsplit(value)
    if url.scheme or url.netloc or not url.path:
        return value

    relative = Path(unquote(url.path).lstrip("/"))
    if not relative.parts or relative.parts[0] != "chapters":
        return value
    if "\\" in url.path or any(part in {".", ".."} for part in relative.parts):
        raise SystemExit(f"{description} has an invalid chapter asset path: {value}")

    source = (public_dir / relative).resolve()
    if not source.is_relative_to((public_dir / "chapters").resolve()) or not source.is_file():
        raise SystemExit(f"{description} points to a missing chapter asset: {value}")

    key = relative.as_posix()
    upload_files[key] = source
    result = f"{public_base_url}/{quote(key, safe='/')}"
    if url.query:
        result += f"?{url.query}"
    if url.fragment:
        result += f"#{url.fragment}"
    return result


for chapter_index, chapter in enumerate(catalog, start=1):
    if not isinstance(chapter, dict):
        raise SystemExit(f"Chapter {chapter_index} in library.json must be an object.")

    cover = chapter.get("cover")
    if not isinstance(cover, str) or not cover:
        raise SystemExit(f"Chapter {chapter_index} has no valid cover path.")
    chapter["cover"] = route_chapter_asset(cover, f"Chapter {chapter_index} cover")

    pages = chapter.get("pages")
    if not isinstance(pages, list) or not pages:
        raise SystemExit(f"Chapter {chapter_index} has no pages.")
    for page_index, page in enumerate(pages, start=1):
        if not isinstance(page, dict) or not isinstance(page.get("src"), str):
            raise SystemExit(f"Chapter {chapter_index}, page {page_index} has no valid source.")
        page["src"] = route_chapter_asset(
            page["src"], f"Chapter {chapter_index}, page {page_index}"
        )

upload_dir.mkdir(parents=True)
for key, source in upload_files.items():
    destination = upload_dir / Path(key)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)

shutil.copytree(public_dir, pages_dir)
(pages_dir / "library.json").write_text(
    json.dumps(catalog, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
site_path = pages_dir / "site.json"
site = json.loads(site_path.read_text(encoding="utf-8"))
if not isinstance(site, dict):
    raise SystemExit("public/site.json must contain a JSON object.")
site["catalogUrl"] = f"{public_base_url}/library.json"
site_path.write_text(
    json.dumps(site, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)

chapter_media = pages_dir / "chapters"
if chapter_media.exists():
    shutil.rmtree(chapter_media)

print(f"Prepared {len(upload_files)} chapter images for R2.")
