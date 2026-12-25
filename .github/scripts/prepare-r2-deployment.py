from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import shutil
import sys
from pathlib import Path
from urllib.error import URLError
from urllib.parse import quote, unquote, urlsplit
from urllib.request import Request, urlopen


if len(sys.argv) != 5:
    raise SystemExit(
        "Usage: prepare-r2-deployment.py PUBLIC_DIR PAGES_DIR R2_PUBLIC_BASE_URL SITE_ORIGIN"
    )

public_dir = Path(sys.argv[1]).resolve()
pages_dir = Path(sys.argv[2]).resolve()
public_base_url = sys.argv[3].rstrip("/")
site_origin = sys.argv[4].rstrip("/")
base_parts = urlsplit(public_base_url)
origin_parts = urlsplit(site_origin)

if base_parts.scheme != "https" or not base_parts.netloc or base_parts.query or base_parts.fragment:
    raise SystemExit("R2_PUBLIC_BASE_URL must be an HTTPS base URL without query or fragment.")
if origin_parts.scheme != "https" or not origin_parts.netloc or origin_parts.path or origin_parts.query or origin_parts.fragment:
    raise SystemExit("SITE_ORIGIN must be an HTTPS origin without path, query, or fragment.")
if pages_dir.exists():
    raise SystemExit("The Pages staging directory must not already exist.")

manifest_path = public_dir / "library.json"
catalog = json.loads(manifest_path.read_text(encoding="utf-8"))
if not isinstance(catalog, list) or not catalog:
    raise SystemExit("public/library.json must contain at least one chapter.")

r2_assets = set()


def route_chapter_asset(value: str, description: str) -> str:
    url = urlsplit(value)
    if url.scheme or url.netloc:
        expected_prefix = f"{base_parts.path.rstrip('/')}/chapters/"
        if (
            url.scheme != "https"
            or url.netloc != base_parts.netloc
            or not url.path.startswith(expected_prefix)
        ):
            raise SystemExit(f"{description} does not point to this R2 bucket: {value}")
        r2_assets.add(value)
        return value

    relative = Path(unquote(url.path.lstrip("/")))
    if (
        "\\" in url.path
        or not relative.parts
        or relative.parts[0] != "chapters"
        or any(part in {".", ".."} for part in relative.parts)
    ):
        raise SystemExit(f"{description} has an invalid chapter asset path: {value}")

    source = (public_dir / relative).resolve()
    if not source.is_relative_to((public_dir / "chapters").resolve()) or not source.is_file():
        raise SystemExit(f"{description} points to a missing chapter asset: {value}")

    key = relative.as_posix()
    result = f"{public_base_url}/{quote(key, safe='/')}"
    if url.query:
        result += f"?{url.query}"
    if url.fragment:
        result += f"#{url.fragment}"
    r2_assets.add(result)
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


def validate_r2_asset(url: str) -> None:
    request = Request(
        url,
        method="HEAD",
        headers={
            "Origin": site_origin,
            "User-Agent": "Mozilla/5.0 (compatible; GitHubActions-R2-Validator/1.0)",
        },
    )
    with urlopen(request, timeout=15) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status}")
        allowed_origin = response.headers.get("Access-Control-Allow-Origin")
        if allowed_origin not in {site_origin, "*"}:
            raise RuntimeError(
                f"CORS does not allow {site_origin} (Access-Control-Allow-Origin: {allowed_origin})"
            )


errors = []
with ThreadPoolExecutor(max_workers=8) as executor:
    futures = {executor.submit(validate_r2_asset, url): url for url in r2_assets}
    for future in as_completed(futures):
        url = futures[future]
        try:
            future.result()
        except (URLError, TimeoutError, RuntimeError) as error:
            errors.append(f"{url}: {error}")
if errors:
    raise SystemExit("R2 image validation failed:\n" + "\n".join(errors))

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

print(f"Validated {len(r2_assets)} R2 chapter images; prepared the Pages artifact.")
