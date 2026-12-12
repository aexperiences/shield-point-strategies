#!/usr/bin/env python3
"""Shield Point Strategies — builds the static site from config.json + templates into out/.
   python3 build.py [--base https://domain/]   (base sets canonical/sitemap/og URLs)"""
import json, os, sys, shutil, hashlib, datetime, re
from jinja2 import Environment, FileSystemLoader, select_autoescape
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'out')
if '--out' in sys.argv: OUT = os.path.abspath(sys.argv[sys.argv.index('--out') + 1])
ASSETS = os.path.join(HERE, 'assets') if os.path.isdir(os.path.join(HERE, 'assets', 'icons')) else None
base = '/'
if '--base' in sys.argv: base = sys.argv[sys.argv.index('--base') + 1].rstrip('/') + '/'
C = json.load(open(os.path.join(HERE, 'config.json')))
env = Environment(loader=FileSystemLoader(os.path.join(HERE, 'templates')), autoescape=select_autoescape(['html']))
NAV = [{'href': '', 'label': 'Home'}, {'href': 'services/', 'label': 'Services'}, {'href': 'approach/', 'label': 'The Layers'},
       {'href': 'readiness/', 'label': 'Readiness check'}, {'href': 'about/', 'label': 'About'}, {'href': 'contact/', 'label': 'Contact'}]
layer_names = {L['id']: L['name'] for L in C['layers']}
def _pages(): return [('', 'home.html', {}), ('services/', 'services.html', {}), ('approach/', 'approach.html', {}), ('readiness/', 'readiness.html', {}),
         ('about/', 'about.html', {}), ('contact/', 'contact.html', {}), ('privacy/', 'privacy.html', {'updated': 'November 4, 2026'})] + [('services/%s/' % s['slug'], 'service.html', {'s': s, 'svc_ld': svc_ld(s)}) for s in C['services']]
os.makedirs(os.path.join(OUT, 'assets'), exist_ok=True)
for f in ('site.css', 'site.js'): shutil.copy(os.path.join(HERE, 'assets', f), os.path.join(OUT, 'assets', f))  # the pictures already live in out/assets
year = datetime.date.today().year; b = C['business']
# Search and answer engines (Nov 4 2026): one structured-data graph on every page — the business, Brian, the website.
LD = json.dumps({'@context': 'https://schema.org', '@graph': [
  {'@type': 'ProfessionalService', '@id': base + '#org', 'name': b['name'], 'slogan': b['tagline'], 'description': b['kind'] + '. ' + C['hero'].get('lede', ''),
   'url': base, 'logo': base + 'assets/logo-shield.png', 'image': base + 'og.png', 'telephone': b['phone_raw'], 'email': b['email'],
   'address': {'@type': 'PostalAddress', 'addressLocality': b['town'], 'addressRegion': 'WA', 'addressCountry': 'US'},
   'geo': {'@type': 'GeoCoordinates', 'latitude': b['lat'], 'longitude': b['lon']},
   'areaServed': [{'@type': 'AdministrativeArea', 'name': n} for n in ('Liberty Lake, WA', 'Spokane County, WA', 'Eastern Washington', 'Kootenai County, ID', 'North Idaho')],
   'knowsAbout': [s['name'] for s in C['services']],
   'hasOfferCatalog': {'@type': 'OfferCatalog', 'name': 'Services', 'itemListElement': [{'@type': 'Offer', 'itemOffered': {'@type': 'Service', 'name': s['name'], 'description': s['short'], 'url': base + 'services/' + s['slug'] + '/'}} for s in C['services']]},
   'founder': {'@id': base + '#brian'}},
  {'@type': 'Person', '@id': base + '#brian', 'name': b['principal'], 'jobTitle': b['principal_title'], 'worksFor': {'@id': base + '#org'}, 'url': base + 'about/'},
  {'@type': 'WebSite', '@id': base + '#site', 'name': b['name'], 'url': base, 'publisher': {'@id': base + '#org'}, 'inLanguage': 'en-US'}]}, ensure_ascii=False).replace('</', '<\\/')
# Dec 12 2026: each service page carries its own Service + breadcrumb + FAQ structured data, naming the towns it serves.
def svc_ld(s):
    url = base + 'services/' + s['slug'] + '/'
    faq = [f for f in C['faqs'] if f['q'].startswith('What does') or f['q'].startswith('How far')]
    return json.dumps({'@context': 'https://schema.org', '@graph': [
      {'@type': 'Service', '@id': url + '#service', 'name': s['name'], 'description': s['short'], 'url': url, 'serviceType': s['name'],
       'provider': {'@id': base + '#org'}, 'areaServed': [{'@type': 'City', 'name': t} for t in b['areas']] + [{'@type': 'AdministrativeArea', 'name': n} for n in ('Spokane County, WA', 'Kootenai County, ID')]},
      {'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': base},
        {'@type': 'ListItem', 'position': 2, 'name': 'Services', 'item': base + 'services/'}, {'@type': 'ListItem', 'position': 3, 'name': s['name'], 'item': url}]},
      {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': f['q'], 'acceptedAnswer': {'@type': 'Answer', 'text': f['a']}} for f in faq]}]}, ensure_ascii=False).replace('</', '<\\/')
pages = _pages()
def render(path, tpl, extra, page_name=None):
    depth = path.count('/'); root = '../' * depth
    idaho = {"Coeur d'Alene", 'Post Falls', 'Hayden', 'Rathdrum', 'Sandpoint'}
    area_links = [{'name': t, 'href': 'directory/' + re.sub(r'[^a-z0-9]+', '-', (t + ('-id' if t in idaho else '-wa')).lower()).strip('-') + '/'} for t in b['areas']]
    ctx = dict(area_links=area_links, ld=LD, b=b, pr=C['principal_record'], h=C['hero'], layers=C['layers'], si=C['services_intro'], services=C['services'], sectors=C['sectors'],
               p=C['process'], r=C['readiness'], faqs=C['faqs'], c=C['contact'], nav=NAV, root=root, base=base, path=path, year=year,
               layer_names=layer_names, page=page_name or (path.strip('/').split('/')[0] or 'home'), noindex=False,
               page_data={'layers': C['layers'], 'readiness': C['readiness'], 'layerNames': layer_names, 'sms': b['sms_raw'], 'email': b['email'],
                          'tz': b['tz'], 'root': root, 'rootPath': ''})
    ctx.update(extra); html = env.get_template(tpl).render(**ctx)
    assert '{{' not in html and '{%' not in html, 'unrendered template in ' + path
    d = os.path.join(OUT, path); os.makedirs(d, exist_ok=True); open(os.path.join(d, 'index.html'), 'w').write(html)
for path, tpl, extra in pages: render(path, tpl, extra)
html404 = env.get_template('404.html').render(ld=LD, b=b, nav=NAV, root='/', base=base, path='404', year=year, page='404', noindex=True, page_data={'root': '/', 'rootPath': ''})
open(os.path.join(OUT, '404.html'), 'w').write(html404)
json.dump({'name': b['name'], 'short_name': b['short'], 'description': b['kind'] + '. ' + b['tagline'], 'start_url': '/', 'scope': '/', 'display': 'standalone',
           'background_color': '#050505', 'theme_color': '#050505', 'icons': [{'src': '/assets/icon-192.png', 'sizes': '192x192', 'type': 'image/png'},
           {'src': '/assets/icon-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any maskable'}]}, open(os.path.join(OUT, 'manifest.webmanifest'), 'w'), indent=1)
files = ['/' + p for p, _, _ in pages] + ['/manifest.webmanifest', '/assets/site.css', '/assets/site.js', '/assets/icon-192.png', '/assets/icon-512.png', '/assets/logo-shield.png', '/assets/logo-lockup.png', '/assets/ae-mark.png']
h = hashlib.sha1(b''.join(open(os.path.join(OUT, f.lstrip('/'), 'index.html') if f.endswith('/') else os.path.join(OUT, f.lstrip('/')), 'rb').read() for f in files)).hexdigest()[:8]
open(os.path.join(OUT, 'sw.js'), 'w').write("""// Shield Point Strategies — keeps the site on the device so it opens offline. Network first, cache as the fallback.
const C='sps-%s',FILES=%s;
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(FILES)).catch(()=>{}));self.skipWaiting();});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))));self.clients.claim();});
self.addEventListener('fetch',e=>{if(e.request.method!=='GET')return;const u=new URL(e.request.url);if(u.origin!==location.origin)return;e.respondWith(fetch(e.request).then(r=>{if(r.ok){const cp=r.clone();caches.open(C).then(c=>c.put(e.request,cp));}return r;}).catch(()=>caches.match(e.request).then(m=>m||caches.match('/'))));});
""" % (h, json.dumps(files)))
open(os.path.join(OUT, 'robots.txt'), 'w').write('User-agent: *\nAllow: /\nSitemap: %ssitemap.xml\n' % base)
# Sitemap (Dec 12 2026): the whole site in one place with last-changed dates, so nothing has to be re-added by hand after a build.
# Core pages, the concept pages, the Safe Places directory (town pages marked noindex stay out), and any /safety/ town pages.
import subprocess, glob
REPO = os.path.dirname(HERE); today = datetime.date.today().isoformat()
def _lastmod(rel):
    f = os.path.join(OUT, rel, 'index.html')
    try:
        head = subprocess.run(['git', '-C', REPO, 'show', 'HEAD:' + os.path.relpath(f, REPO)], capture_output=True).stdout
        if head and head == open(f, 'rb').read():
            d = subprocess.run(['git', '-C', REPO, 'log', '-1', '--format=%cs', '--', os.path.relpath(f, REPO)], capture_output=True, text=True).stdout.strip()
            if d: return d
    except Exception: pass
    return today
EXTRA = ['walkthrough/', 'first-ninety/', 'first-ninety/drill/', 'tabletop/', 'tabletop/table/']
urls = [p for p, _, _ in pages] + [e for e in EXTRA if os.path.exists(os.path.join(OUT, e, 'index.html'))]
for folder in ('directory', 'safety'):
    if os.path.exists(os.path.join(OUT, folder, 'index.html')): urls.append(folder + '/')
    for f in sorted(glob.glob(os.path.join(OUT, folder, '*', 'index.html'))):
        if 'name="robots" content="noindex' not in open(f, encoding='utf-8').read(): urls.append(os.path.relpath(os.path.dirname(f), OUT) + '/')
open(os.path.join(OUT, 'sitemap.xml'), 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join('<url><loc>%s%s</loc><lastmod>%s</lastmod></url>\n' % (base, u, _lastmod(u)) for u in urls) + '</urlset>\n')
# vercel.json is copied whole from the repo root (it carries the security headers AE Comply checks; Nov 6 2026).
_RV = os.path.join(os.path.dirname(HERE), 'vercel.json')
if os.path.abspath(OUT) != os.path.dirname(HERE): shutil.copyfile(_RV, os.path.join(OUT, 'vercel.json'))
print('built', len(pages), 'pages →', OUT, 'cache', h)
