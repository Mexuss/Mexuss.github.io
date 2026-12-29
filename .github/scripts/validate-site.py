import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


site_root = Path(sys.argv[1]).resolve()
errors = []


def report_missing(path: Path) -> None:
    if not path.is_file():
        errors.append(f"Arquivo ausente: {path.relative_to(site_root)}")


def check_asset(value: str, source: str) -> None:
    url = urlsplit(value)
    if url.scheme or url.netloc or not url.path:
        return

    relative_path = Path(unquote(url.path).lstrip("/"))
    if "\\" in url.path or any(part in {".", ".."} for part in relative_path.parts):
        errors.append(f"{source} contém um caminho de imagem inválido: {value}")
        return
    if relative_path.parts and relative_path.parts[0] == "chapters":
        return

    asset = (site_root / relative_path).resolve()
    if not asset.is_relative_to(site_root) or not asset.is_file():
        errors.append(f"{source} referencia arquivo local ausente: {value}")


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags = set()
        self.assets = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.add(tag)
        for name, value in attrs:
            if name in {"href", "src"} and value:
                self.assets.append(value)


for relative in ("index.html", "style.css", "app.js", "library.json", "site.json", "announcements.txt"):
    report_missing(site_root / relative)

announcements_path = site_root / "announcements.txt"
if announcements_path.is_file():
    try:
        for line_number, line in enumerate(announcements_path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.startswith("!["):
                continue
            image = re.fullmatch(r"!\[([^\]]+)\]\(([^)]+)\)", line)
            if not image:
                errors.append(f"announcements.txt, linha {line_number}: formato de imagem inválido")
                continue
            alt, source = image.groups()
            url = urlsplit(source)
            image_path = Path(unquote(url.path))
            if (
                not alt.strip()
                or url.scheme
                or url.netloc
                or not url.path
                or not image_path.parts
                or image_path.parts[0] != "images"
                or url.path.startswith("/")
                or "\\" in url.path
                or any(part in {".", ".."} for part in image_path.parts)
                or image_path.suffix.lower() not in {".avif", ".gif", ".jpeg", ".jpg", ".png", ".webp"}
            ):
                errors.append(f"announcements.txt, linha {line_number}: caminho ou texto alternativo inválido")
                continue
            check_asset(source, f"announcements.txt, linha {line_number}")
    except (OSError, UnicodeError) as error:
        errors.append(f"Não foi possível ler announcements.txt: {error}")

index_path = site_root / "index.html"
if index_path.is_file():
    parser = PageParser()
    try:
        parser.feed(index_path.read_text(encoding="utf-8"))
        parser.close()
        for required_tag in ("html", "head", "body", "main"):
            if required_tag not in parser.tags:
                errors.append(f"index.html não contém a tag <{required_tag}>")
        for asset in parser.assets:
            check_asset(asset, "index.html")
    except (OSError, UnicodeError, ValueError) as error:
        errors.append(f"Não foi possível ler index.html: {error}")

for relative in ("library.json", "site.json"):
    path = site_root / relative
    if not path.is_file():
        continue
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        errors.append(f"{relative} não contém JSON válido: {error}")
        continue

    if relative == "library.json":
        if not isinstance(data, list) or not data:
            errors.append("library.json deve conter pelo menos um capítulo")
            continue
        for index, chapter in enumerate(data):
            if not isinstance(chapter, dict):
                errors.append(f"Capítulo {index + 1} em library.json não é um objeto")
                continue
            for key in ("cover",):
                if not isinstance(chapter.get(key), str) or not chapter[key]:
                    errors.append(f"Capítulo {index + 1} não tem {key} válido")
                else:
                    check_asset(chapter[key], f"library.json, capítulo {index + 1}")
            pages = chapter.get("pages")
            if not isinstance(pages, list) or not pages:
                errors.append(f"Capítulo {index + 1} não tem páginas")
                continue
            for page_index, page in enumerate(pages):
                if not isinstance(page, dict) or not isinstance(page.get("src"), str):
                    errors.append(
                        f"Página {page_index + 1} do capítulo {index + 1} não tem src válido"
                    )
                else:
                    check_asset(
                        page["src"],
                        f"library.json, capítulo {index + 1}, página {page_index + 1}",
                    )
    elif not isinstance(data, dict):
        errors.append("site.json deve conter um objeto JSON")
    elif relative == "site.json":
        catalog_url = data.get("catalogUrl")
        if not isinstance(catalog_url, str) or not catalog_url:
            errors.append("site.json deve conter catalogUrl")
        else:
            parsed_catalog_url = urlsplit(catalog_url)
            if (
                parsed_catalog_url.scheme != "https"
                or not parsed_catalog_url.netloc
                or parsed_catalog_url.username
                or parsed_catalog_url.password
            ):
                errors.append("site.json catalogUrl deve ser uma URL HTTPS pública")

if errors:
    print("\n".join(f"::error::{error}" for error in errors))
    sys.exit(1)

print("Site validado: arquivos essenciais, HTML e JSON; imagens de capítulos serão verificadas no R2.")
