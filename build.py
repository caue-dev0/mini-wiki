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
    text = path_md.read_text(encoding='utf-8')
    try:
        meta, body = parse_frontmatter(text)
    except ArticleError as error:
        raise ArticleError(f'{path_md}: {error}') from error

    if not meta.get('title'):
        raise ArticleError(f"{path_md}: 'title' ausente no front matter")

    return {**meta, 'body': body}

def convert_article():
    articles = []
    for path_md in CONTENT_DIR.rglob('*.md'):
        try:
            article = load_article(path_md)
        except ArticleError as error:
            print(f'AVISO: {error} - arquivo ignorado')
            continue

        article['html'] = markdown.markdown(
            article['body'], extensions=['fenced_code', 'tables']
        )

        article['categoria'] = path_md.parent.name
        article['slug'] = path_md.stem
        article['url'] = f"{BASE_URL}/{article['categoria']}/{article['slug']}.html"
        article.append(article)
    return article


# Prenche o template article.html
def render_article(article):
    tpl_article = env.get_template('article.html')
    return tpl_article.render(article=article)

# limpa o diretório /docs
def clean_output():
    if OUTPUT_DIR.is_dir():
        shutil.rmtree(OUTPUT_DIR)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def build_all(dev=False):
    if not dev:
        clean_output()

    for path_md in CONTENT_DIR.rglob('*.md'):
        try:
            articles = load_article(path_md)
            html = render_article(articles)
            write_file(path_md, html)

            tpl_index = env.get_template('index.html')
            index_html = tpl_index.render(articles=articles)
            (OUTPUT_DIR / 'index.html').write_text(index_html, encoding='utf-8')

            shutil.copy(STATIC_DIR / 'style.css', OUTPUT_DIR / 'style.css')
        except ArticleError as error:
            raise ArticleError(f'{path_md}: {error}') from error

# escreve o html no destino
def write_file(path_md, html_final):
    path_public = OUTPUT_DIR / path_md.parent.name / f'{path_md.stem}.html'
    path_public.parent.mkdir(parents=True, exist_ok=True)
    path_public.write_text(html_final, encoding='utf-8')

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
