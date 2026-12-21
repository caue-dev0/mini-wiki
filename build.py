from pathlib import Path
import markdown
import argparse
import shutil
from jinja2 import Environment, FileSystemLoader

BASE_DIR = Path(__file__).resolve().parent

CONTENT_DIR = BASE_DIR / 'content'
TEMPLATES_DIR = BASE_DIR / 'templates'
STATIC_DIR = BASE_DIR / 'static'
OUTPUT_DIR = BASE_DIR / 'docs'

SITE_NAME = 'Mini-Wiki'
BASE_URL = '/mini-wiki'

env = Environment(loader=FileSystemLoader(TEMPLATES_DIR))
env.globals['base_url'] = BASE_URL
env.globals['site_name'] = SITE_NAME

class ArticleError(Exception):
    """Erro em um arquivo de artigo (front matter ausente ou malformado)."""

def parse_frontmatter(text):
    """ Valida o conteúdo e retorna o meta e o body. """
    if not text.startswith('---'):
        raise ArticleError('Front matter ausente')

    blocks = text.split('---', 2)
    if len(blocks) < 3:
        raise ArticleError('Front matter incompleto')

    metadata = {}
    for line in blocks[1].strip().splitlines():
        if ':' not in line:
            raise ArticleError('Linha inválida no front matter')

        key, _, value = line.partition(':')
        metadata[key.strip()] = value.strip()

    return metadata, blocks[2].strip()

# Lê um .md e retorna um meta, body
def load_article(path_md):
    text = Path(path_md).read_text(encoding='utf-8')

    try:
        meta, body = parse_frontmatter(text)
    except ArticleError as error:
        raise ArticleError(f'{path_md}: {error}') from error
    if not meta.get('title'):
        raise ArticleError('Título indisponível')

    return {**meta, 'body': body}

def clean_output():
    if OUTPUT_DIR.is_dir():
        shutil.rmtree(OUTPUT_DIR)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        
def build_article():
    articles = []
    for path_md in Path(CONTENT_DIR).rglob('*.md'):
        try:
            article = load_article(path_md)
        except ArticleError as error:
            print(f'AVISO: {error} - arquivo ignorado')
            continue

        html = markdown.markdown(
            article.get('body'),
            extensions=['fenced_code', 'tables']
        )

        if path_md.parent == CONTENT_DIR:
            category = ''
        else:
            category = path_md.parent.name

        slug = path_md.stem

        if category:
            url = f'{BASE_URL}/{category}/{slug}.html'
        else:
            url = f'{BASE_URL}/{slug}.html'

        articles.append({
            **article,
            'html': html,
            'category': category,
            'slug': slug,
            'url': url
        })

    return articles

def write_article(articles):
    for article in articles:
        tpl_article = env.get_template('article.html')
        html = tpl_article.render(article=article) 

        if article['category']:
            path_public = OUTPUT_DIR / article['category'] / f'{article['slug']}.html'
        else:
            path_public = OUTPUT_DIR / f"{article['slug']}.html"

        path_public.parent.mkdir(parents=True, exist_ok=True)
        path_public.write_text(html, encoding='utf-8')

def write_index(articles):
    tpl_index = env.get_template('index.html')
    index_html = tpl_index.render(articles=articles)
    (OUTPUT_DIR / 'index.html').write_text(index_html, encoding='utf-8')

def copy_static():
    shutil.copy(STATIC_DIR / 'style.css', OUTPUT_DIR / 'style.css')

def build_all(dev=False):
    if not dev:
        clean_output()

    articles = build_article()
    write_article(articles)
    write_index(articles)
    copy_static()

def development_mode():
    parser = argparse.ArgumentParser(description='Modo de desenvolvimento.')
    parser.add_argument('-d', '--dev-mode', action='store_true', help='Programa em modo de desenvolvimento')
    args = parser.parse_args()

    return args.dev_mode

def main(dev=False):
    build_all(dev=dev)


if __name__ == '__main__':
    dev = development_mode()
    main(dev=dev)
