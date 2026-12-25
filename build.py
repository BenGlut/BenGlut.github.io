#!/usr/bin/env python3
"""build.py [--offline]: read the public figures from GitHub, then write the page in every language to public/.

The words are in text/<lang>.toml (English is the reference: every file has the same keys). The figures are kept in data.json,
which is used as it is when GitHub does not answer. Standard library only."""
import html, json, os, pathlib, shutil, sys, tomllib, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
OUT, SITE, ME = ROOT / 'public', 'https://benglut.github.io', 'BenGlut'
GUIDES = SITE + '/Recomp-Playstation-Games-PSX'
LANGS = ['en', 'fr', 'de', 'es', 'it']
GAMES = [('final-bout', 'Dragon Ball - Final Bout', 'DragonBallFinalBoutRecomp'), ('micro-machines-v3', 'Micro Machines V3', 'MicroMachinesV3Recomp'),
         ('gta', 'Grand Theft Auto', 'GrandTheftAutoRecomp'), ('micro-maniacs', 'Micro Maniacs', 'MicroManRecomp')]
TIGER = [('studio', 'Tiger Studio', 'TigerTag-Studio-Manager'), ('scale', 'TigerScale V3', 'Tiger-Scale-V3'), ('touch', 'Tiger Touch', 'Tiger-Touch'),
         ('spool', 'TigerSpool', 'TigerSpool-RFID'), ('pod', 'TigerPOD', 'TigerPOD')]
OTHERS = [('psxrecomp', 'psxrecomp', 'RetroPortingToolKit/psxrecomp'), ('nugget', 'OpenBIOS (nugget)', 'pcsx-redux/nugget'),
          ('micromaniacs', 'MicroManRecomp', 'Taktloss/MicroManRecomp')]


def api(path, **query):
    head = {'Accept': 'application/vnd.github+json', 'User-Agent': 'profile-page'}
    if os.environ.get('GH_TOKEN'): head['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
    url = 'https://api.github.com/' + path + ('?' + urllib.parse.urlencode(query) if query else '')
    with urllib.request.urlopen(urllib.request.Request(url, headers=head), timeout=30) as r: return json.load(r)


def count(q): return api('search/issues', q='author:%s is:pr is:public %s' % (ME, q), per_page=1)['total_count']


def facts():
    games = {}
    for id, _, repo in GAMES:
        rel = [r for r in api('repos/%s/%s/releases' % (ME, repo), per_page=100) if not r['draft'] and not r['prerelease']]
        games[id] = {'version': rel[0]['tag_name'].lstrip('v') if rel else '', 'downloads': sum(a['download_count'] for r in rel for a in r['assets'])}
    return {'games': games, 'merged': count('is:merged -user:' + ME),
            'others': {id: {'merged': count('is:merged repo:' + repo), 'open': count('is:open repo:' + repo)} for id, _, repo in OTHERS}}


def page(lang, T, D):
    t = {k: html.escape(v, quote=True) for k, v in T[lang].items()}
    home = {l: '/' if l == 'en' else '/%s/' % l for l in LANGS}
    guide = GUIDES + ('' if lang == 'en' else '/' + lang)
    num = lambda n: format(n, ',').replace(',', '.' if lang in ('de', 'es', 'it') else '\u202f' if lang == 'fr' else ',')
    img = lambda id, w, h, alt='', lazy=True: '<img src="/img/%s.jpg" width="%d" height="%d" alt="%s"%s>' % (id, w, h, alt, ' loading="lazy"' if lazy else '')
    ld = {'@context': 'https://schema.org', '@type': 'ProfilePage', 'url': SITE + home[lang], 'inLanguage': lang,
          'mainEntity': {'@type': 'Person', 'name': ME, 'alternateName': ME, 'url': SITE + '/', 'description': T[lang]['desc'], 'sameAs': ['https://github.com/' + ME],
                         'knowsAbout': ['static recompilation', 'PlayStation', '3D printing', 'NFC', 'firmware']}}
    games = ''.join('<li><a href="%s/games/%s/">%s<b>%s</b><span>%s</span></a></li>' % (guide, id, img(id, 640, 480), name, t['version'].format(v=D['games'][id]['version']))
                    for id, name, _ in GAMES)
    tiger = ''.join('<li class="%s"><a href="https://github.com/TigerTag-Project/%s">%s<b>%s</b><span>%s</span></a></li>' % (id, repo, img(id, *size(id)), name, t[id]) for id, name, repo in TIGER)
    tools = ''.join('<li><a href="/%s/">%s<b>%s</b><span>%s</span></a></li>' % (path, img(id, *size(id)), name, t[id])
                    for id, name, path in (('sliceforge', 'SliceForge', 'sliceforge'), ('field', t['field_n'], 'pn532-field-playground')))
    others = ''.join('<li><h3><a href="https://github.com/%s">%s</a></h3><p>%s</p><p class="n"><a href="https://github.com/%s/pulls?q=%s">%s%s</a></p></li>' % (
        repo, name, t[id], repo, urllib.parse.quote_plus('is:pr author:' + ME), t['merged'].format(n=D['others'][id]['merged']),
        ' · ' + t['open'].format(n=D['others'][id]['open']) if D['others'][id]['open'] else '') for id, name, repo in OTHERS)
    figures = ''.join('<div><dt>%s</dt><dd>%s</dd></div>' % (t[k], num(n)) for k, n in (
        ('fig_games', len(GAMES)), ('fig_downloads', sum(g['downloads'] for g in D['games'].values())), ('fig_prs', D['merged'])))
    langs = ''.join('<a href="%s" lang="%s" hreflang="%s"%s>%s</a>' % (home[l], l, l, ' aria-current="page"' if l == lang else '', T[l]['lang']) for l in LANGS)
    codes = ''.join('<a href="%s" lang="%s" hreflang="%s" title="%s"%s>%s</a>' % (home[l], l, l, T[l]['lang'], ' aria-current="page"' if l == lang else '', l.upper()) for l in LANGS)
    return f'''<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>{t['title']}</title><meta name="description" content="{t['desc']}">
<link rel="canonical" href="{SITE}{home[lang]}">{''.join(f'<link rel="alternate" hreflang="{l}" href="{SITE}{home[l]}">' for l in LANGS)}<link rel="alternate" hreflang="x-default" href="{SITE}/">
<link rel="icon" href="/favicon.svg" type="image/svg+xml"><meta name="theme-color" content="#0d0d0f">
<meta property="og:type" content="profile"><meta property="og:title" content="{t['title']}"><meta property="og:description" content="{t['desc']}"><meta property="og:url" content="{SITE}{home[lang]}"><meta property="og:image" content="{SITE}/img/card.jpg">
<script>try{{if(localStorage.getItem("theme")==="light")document.documentElement.dataset.theme="light"}}catch(e){{}}</script><link rel="stylesheet" href="/style.css"><script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace('<', chr(92) + 'u003c')}</script></head><body>
<header class="band"><nav><a href="{home[lang]}"><b>BenGlut</b></a><a href="#games">{t['nav_games']}</a><a href="#print">{t['nav_print']}</a><a href="#tools">{t['nav_tools']}</a><a href="#contrib">{t['nav_contrib']}</a><span class="codes" role="group" aria-label="{t['nav_lang']}">{codes}</span><button class="theme" type="button" aria-label="{t['nav_theme']}" title="{t['nav_theme']}" hidden><svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2"/><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor"/></svg></button><a class="gh" href="https://github.com/{ME}">GitHub</a></nav>
<div class="hero"><div><h1>{t['h1']}</h1><p>{t['lead']}</p></div>{(ROOT / 'hero.svg').read_text().replace('ALT', t['art'])}</div>
<dl>{figures}</dl></header><main>
<section class="band dark" id="games"><div class="top"><h2>{t['games_h']}</h2><div><p>{t['games_p']}</p><p><a class="btn" href="{guide}/">{t['games_a']}</a></p></div></div><ul class="games">{games}</ul></section>
<section class="band" id="print"><div class="top"><h2>{t['print_h']}</h2><div><p>{t['print_p']}</p><p><a class="btn" href="https://tigersystem.io/">{t['print_a']}</a></p></div></div><ul class="tiger">{tiger}<li class="guide"><a href="https://github.com/TigerTag-Project/TigerTag-RFID-Guide"><b>{t['guide_n']}</b><span>{t['guide']}</span></a></li></ul></section>
<section class="band grey" id="tools"><h2>{t['tools_h']}</h2><ul class="tools">{tools}</ul></section>
<section class="band" id="contrib"><h2>{t['contrib_h']}</h2><ul class="others">{others}</ul></section></main>
<footer class="band"><nav aria-label="{t['nav_lang']}">{langs}</nav><p>{t['foot_legal']} {t['foot_auto']} <a href="https://github.com/{ME}">GitHub</a> · <a href="https://github.com/{ME}/{ME}.github.io">{t['foot_src']}</a></p></footer>
<script>(b=>{{b.hidden=false;b.onclick=()=>{{const d=document.documentElement,l=d.dataset.theme==="light";l?delete d.dataset.theme:d.dataset.theme="light";try{{localStorage.setItem("theme",l?"dark":"light")}}catch(e){{}}}}}})(document.querySelector(".theme"))</script>
</body></html>
'''


def size(id):
    """width and height of a JPEG"""
    b = (ROOT / 'static/img' / (id + '.jpg')).read_bytes(); i = 2
    while b[i + 1] not in (0xC0, 0xC2): i += 2 + int.from_bytes(b[i + 2:i + 4], 'big')
    return int.from_bytes(b[i + 7:i + 9], 'big'), int.from_bytes(b[i + 5:i + 7], 'big')


def main():
    T = {l: tomllib.loads((ROOT / 'text' / (l + '.toml')).read_text()) for l in LANGS}
    for l in LANGS:
        if T[l].keys() != T['en'].keys(): sys.exit('text/%s.toml: keys that differ from English: %s' % (l, sorted(T[l].keys() ^ T['en'].keys())))
    saved = ROOT / 'data.json'
    if '--offline' not in sys.argv:
        try: saved.write_text(json.dumps(facts(), indent=1) + '\n')
        except OSError as e: print('GitHub did not answer, the saved figures are used:', e, file=sys.stderr)
    D = json.loads(saved.read_text())
    shutil.rmtree(OUT, ignore_errors=True); shutil.copytree(ROOT / 'static', OUT)
    for l in LANGS:
        p = OUT / ('' if l == 'en' else l) / 'index.html'; p.parent.mkdir(exist_ok=True); p.write_text(page(l, T, D))
    urls = [SITE + ('/' if l == 'en' else '/%s/' % l) for l in LANGS]
    (OUT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="utf-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>\n' % ''.join('<url><loc>%s</loc></url>' % u for u in urls))
    (OUT / 'robots.txt').write_text('User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\nSitemap: %s/sitemap.xml\n' % (SITE, GUIDES))
    e = T['en']
    (OUT / 'llms.txt').write_text('# BenGlut\n\n> %s\n\n## %s\n\n%s Guides: %s/llms.txt\n\n%s\n\n## %s\n\n%s\n\n%s\n\n## %s\n\n%s\n' % (
        e['desc'], e['games_h'], e['games_p'], GUIDES, '\n'.join('- [%s](%s/games/%s/): version %s, https://github.com/%s/%s' % (n, GUIDES, i, D['games'][i]['version'], ME, r) for i, n, r in GAMES),
        e['print_h'], e['print_p'], '\n'.join('- [%s](https://github.com/TigerTag-Project/%s): %s' % (n, r, e[i]) for i, n, r in TIGER),
        e['contrib_h'], '\n'.join('- [%s](https://github.com/%s): %s' % (n, r, e[i]) for i, n, r in OTHERS)))
    print('built', ', '.join(LANGS), D)


if __name__ == '__main__': main()
