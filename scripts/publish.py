"""Convert final PDF exports into a static comic library. Run from any directory."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / 'public'
PREVIEW = ROOT / 'local-preview'
sys.path.insert(0, str(ROOT / '.packages'))


def sync_public_assets():
    PREVIEW.mkdir(exist_ok=True)
    for source in PUBLIC.iterdir():
        if source.name in {'chapters', 'library.json'}:
            continue
        destination = PREVIEW / source.name
        if source.is_dir():
            shutil.copytree(source, destination, dirs_exist_ok=True)
        else:
            shutil.copy2(source, destination)


def slugify(value):
    value = unicodedata.normalize('NFKD', value).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', value).strip('-')


def main():
    parser = argparse.ArgumentParser(description='Publicar PDFs como capítulos do leitor.')
    parser.add_argument('pdf', nargs='*', type=Path, help='Sem argumentos: processa exports/*.pdf')
    parser.add_argument('--title', help='Título de um único capítulo')
    parser.add_argument('--slug', help='Identificador estável de um único capítulo (para atualizar revisões)')
    parser.add_argument('--width', type=int, default=1600)
    args = parser.parse_args()
    export_root = ROOT / 'exports'
    def natural(path):
        return [int(p) if p.isdigit() else p.casefold() for p in re.split(r'(\d+)', path.as_posix())]
    sources = args.pdf or sorted((p for p in export_root.rglob('*') if p.suffix.lower() == '.pdf'), key=natural)
    if not sources:
        parser.error('Coloque PDFs em exports/ ou informe o caminho de um PDF.')
    if (args.title or args.slug) and len(sources) != 1:
        parser.error('--title e --slug exigem um único PDF.')
    if not 400 <= args.width <= 3000:
        parser.error('--width deve estar entre 400 e 3000.')
    sync_public_assets()
    manifest = PREVIEW / 'library.json'
    chapters = json.loads(manifest.read_text(encoding='utf-8')) if manifest.exists() else []
    published = []
    seen = set()
    for source in sources:
        source = source.resolve()
        try:
            relative = source.relative_to(export_root.resolve())
        except ValueError:
            relative = Path(source.name)
        folders = list(relative.parts[:-1])
        groups = folders[:1]
        slug = args.slug or '--'.join(slugify(p) for p in relative.with_suffix('').parts)
        slug = '--'.join(slugify(p) for p in slug.split('--'))
        if slug in seen:
            parser.error(f'Identificador duplicado: {slug}')
        seen.add(slug)
        if not slug:
            parser.error('Nome do capítulo inválido.')
        with source.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        previous = next((c for c in chapters if c['id'] == slug), None)
        if previous is None:
            previous = next((c for c in chapters if c.get('sourceHash') == digest and c.get('width') == args.width), None)
        title = args.title or source.stem
        label = folders[-1] if len(folders) > 1 else source.stem
        if previous and previous.get('sourceHash') == digest and previous.get('width') == args.width:
            chapter = dict(previous, id=slug, title=title, groups=groups, label=label)
            version = f'{digest[:16]}-{args.width}'
            chapter['cover'] = chapter['cover'].split('?')[0] + f'?v={version}'
            chapter['pages'] = [dict(page, src=page['src'].split('?')[0] + f'?v={version}') for page in chapter['pages']]
            published.append(chapter)
            continue
        destination = PREVIEW / 'chapters' / slug
        import pymupdf
        if not hasattr(pymupdf, 'open'):
            raise SystemExit('Execute: python -m pip install --target .packages --upgrade -r requirements.txt')
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=destination.parent) as staging:
            stage = Path(staging)
            pages = []
            with pymupdf.open(source) as doc:
                if doc.needs_pass or not len(doc):
                    raise ValueError('O PDF precisa estar desbloqueado e conter páginas.')
                for index, page in enumerate(doc):
                    pix = page.get_pixmap(matrix=pymupdf.Matrix(args.width / page.rect.width, args.width / page.rect.width), colorspace=pymupdf.csRGB, alpha=False)
                    name = f'{index + 1:04d}.jpg'
                    pix.save(stage / name, jpg_quality=88)
                    pages.append({'src': f'chapters/{slug}/{name}', 'width': pix.width, 'height': pix.height})
                    if index == 0:
                        cover = page.get_pixmap(matrix=pymupdf.Matrix(480 / page.rect.width, 480 / page.rect.width), colorspace=pymupdf.csRGB, alpha=False)
                        cover.save(stage / 'cover.jpg', jpg_quality=85)
                    print(f'{source.name}: página {index + 1}/{len(doc)}', flush=True)
            if destination.exists():
                shutil.rmtree(destination)
            shutil.copytree(stage, destination)
        chapter = {'id': slug, 'title': title, 'groups': groups, 'label': label, 'cover': f'chapters/{slug}/cover.jpg', 'pages': pages, 'sourceHash': digest, 'width': args.width}
        version = f'{digest[:16]}-{args.width}'
        chapter['cover'] += f'?v={version}'
        for page in chapter['pages']:
            page['src'] += f'?v={version}'
        published.append(chapter)
        if previous:
            chapters[chapters.index(previous)] = chapter
        else:
            chapters.append(chapter)
        manifest.write_text(json.dumps(chapters, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if not args.pdf:
        chapters = published
    else:
        for chapter in published:
            chapters = [c for c in chapters if c['id'] != chapter['id']]
            chapters.append(chapter)
    manifest.write_text(json.dumps(chapters, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    site = json.loads((ROOT / 'site.json').read_text(encoding='utf-8'))
    site['localPreview'] = True
    site['goatcounterCode'] = ''
    (PREVIEW / 'site.json').write_text(json.dumps(site, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Prévia local pronta. Execute visualizar.cmd para abrir o leitor.')


if __name__ == '__main__':
    main()
