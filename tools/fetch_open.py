"""Laser heights and GeoDanmark from Datafordeler for the map area.

fetch_open.py check            is the service there, is the key there, what is the area
fetch_open.py list             what can be downloaded and how large it is (small answers only)
fetch_open.py vector           GeoDanmark: buildings, road edges, trees and more, Odense Kommune only
fetch_open.py points           laser points, 1 km squares that touch the area

The key is read from outside the project and is never printed or written anywhere.
Everything lands in data/raw/open/, which is not part of the public copy.
"""
import json, os, re, shutil, sys, urllib.error, urllib.parse, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
KEYFILE = os.environ.get('ODM_KEYFILE', 'E:/OdenseKeys/datafordeler.txt')
OUT = os.path.join(ROOT, 'data', 'raw', 'open')
API = 'https://api.datafordeler.dk/FileDownloads/'
KOMMUNE = '0461'   # Odense
SPARE = 40e9       # always leave this much free on the disk
WANT = ['Bygning', 'Vejkant', 'Trae', 'Traegruppe', 'Mast', 'Helle', 'Hegn', 'Hoejspaendingsledning', 'Soe', 'Vandloebskant', 'Parkering', 'Skraent', 'Bygvaerk',
        'Vejmidte', 'Chikane', 'StatueSten', 'Skorsten', 'TekniskAnlaegPunkt', 'TekniskAnlaegFlade', 'AnlaegDiverse', 'Plads', 'Trafikhegn', 'Telemast', 'Broenddaeksel',
        'Nedloebsrist', 'Dige', 'Jernbane', 'Bassin', 'Sportsbane', 'Fotoindex', 'Skov', 'KratBevoksning', 'BadeBaadebro', 'Systemlinje']


def key():
    try:
        k = open(KEYFILE, encoding='utf-8-sig').read().strip()
    except OSError:
        sys.exit('no key file yet')
    if not k or re.search(r'\s', k):
        sys.exit('the key file should hold the key alone, on one line')
    return k


def call(method, ver, k=None, timeout=120, **q):
    """Open a request. Errors are rewritten so that the address with the key never shows."""
    if k:
        q['apiKey'] = k
    try:
        return urllib.request.urlopen(urllib.request.Request(f'{API}{ver}/{method}?' + urllib.parse.urlencode(q),
                                      headers={'User-Agent': 'map-builder/1.0', 'Content-Type': 'application/json'}), timeout=timeout)
    except urllib.error.HTTPError as e:
        t = e.read(400).decode('utf8', 'replace')
        raise RuntimeError(f'{method}: {e.code} ' + (t.replace(k, '***') if k else t)) from None
    except urllib.error.URLError as e:
        raise RuntimeError(f'{method}: {e.reason}') from None


def box():
    import area
    return area.AREA.bounds


def utm():
    a, b, c, d = box()
    return dict(minx=int(587000 + a), miny=int(6139800 + b), maxx=int(587000 + c), maxy=int(6139800 + d))


def save(r, name):
    """Write to a .part file first, so a broken download is never taken for a whole one."""
    os.makedirs(OUT, exist_ok=True)
    n = int(r.headers.get('Content-Length') or 0)
    free = shutil.disk_usage(OUT).free
    if free - n < SPARE:
        sys.exit(f'stopped: {n/1e9:.1f} GB needed, {free/1e9:.0f} GB free')
    p = os.path.join(OUT, name); got = 0
    with open(p + '.part', 'wb') as f:
        while b := r.read(1 << 20):
            f.write(b); got += len(b)
            if got % (256 << 20) < (1 << 20) and shutil.disk_usage(OUT).free < SPARE:
                sys.exit('stopped: the disk is getting full')
    if n and got != n:
        sys.exit(f'{name}: only {got} of {n} bytes arrived')
    os.replace(p + '.part', p)
    print(name, f'{got/1e6:.1f} MB', flush=True)


def main(what):
    if what == 'check':
        print('area', utm(), 'free GB', round(shutil.disk_usage(ROOT).free / 1e9), 'key file', os.path.exists(KEYFILE))
        try:
            print(call('GetAvailableFileDownloads', 'v2.0', Register='GEODKV').status)
        except RuntimeError as e:
            print('without a key:', str(e)[:200])
        return
    k = key()
    if what == 'list':
        for m, v, q in (('GetAvailableFileDownloads', 'v2.0', dict(Register='GEODKV')),
                        ('GetPointCloudMultipleSize', 'v1.0', dict(utm(), register='dhm', version=1, datasetname='punktsky')),
                        ('GetPointCloudMultipleSize', 'v1.0', dict(utm(), register='dhm', version=1, datasetname='punktsky2023')),
                        ('GetRasterMultipleSize', 'v1.0', dict(utm(), register='GeoDKO', version=1, datasetname='GeoDKO'))):
            try:
                t = call(m, v, k, **q).read().decode('utf8', 'replace').replace(k, '***')
                os.makedirs(OUT, exist_ok=True)
                open(os.path.join(OUT, f'list_{m}_{q.get("datasetname", "")}.json'), 'w', encoding='utf8').write(t)
                print(m, q.get('datasetname', ''), t[:500])
            except RuntimeError as e:
                print(str(e)[:300])
    elif what == 'vector':
        for e in dict.fromkeys(WANT):
            if os.path.exists(os.path.join(OUT, e + '.zip')):
                continue
            try:
                save(call('GetFile', 'v1.0', k, 600, Register='GEODKV', LatestTotalForEntity=e, Type='Current', Format='GPKG', MunicipalityCode=KOMMUNE, Version=4), e + '.zip')
            except RuntimeError as x:
                print(e, str(x)[:200])
    elif what == 'raster':
        raster(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != 'dry' else 'DHM')
    elif what == 'points':
        u = utm(); ds = os.environ.get('ODM_POINTS', 'punktsky')
        for n in range(u['miny'] // 1000, u['maxy'] // 1000 + 1):
            for e in range(u['minx'] // 1000, u['maxx'] // 1000 + 1):
                f = f'{ds}_{n}_{e}.zip'
                if os.path.exists(os.path.join(OUT, f)):
                    continue
                try:
                    save(call('GetPointCloudMultipleFiles', 'v1.0', k, 900, minx=e * 1000 + 1, miny=n * 1000 + 1, maxx=e * 1000 + 999, maxy=n * 1000 + 999,
                              register='dhm', version=1, datasetname=ds), f)
                except RuntimeError as x:
                    print(f, str(x)[:200])


def rasters(k, **q):
    F = []; n = 1
    while True:
        d = json.load(call('GetAvailableRasterFileDownloads', 'v1.0', k, PageNumber=n, **q)); F += d['availableFileDownloads']
        if n >= d['paginationMetadata']['totalPages']:
            return F
        n += 1


def raster(dataset, register='DHM'):
    """Newest delivery of every 1 km square that touches the area."""
    k = key(); u = utm(); F = rasters(k, Register=register, DataSetName=dataset, MinX=u['minx'], MinY=u['miny'], MaxX=u['maxx'], MaxY=u['maxy'])
    new = {}
    for f in F:
        if f['fileName'] not in new or f['dataDeliveryNumber'] > new[f['fileName']]['dataDeliveryNumber']: new[f['fileName']] = f
    print(dataset, len(new), 'files', round(sum(f['fileSizeInBytes'] for f in new.values()) / 1e6), 'MB', sorted({(f['dataDeliveryNumber'], f['generationTime'][:10]) for f in new.values()}), flush=True)
    if 'dry' in sys.argv: print([(f['fileName'], round(f['fileSizeInBytes']/1e6)) for f in list(new.values())[:4]]); return
    for f in new.values():
        n = dataset + '_' + f['fileName']
        if not os.path.exists(os.path.join(OUT, n)):
            try: save(call('GetRasterFile', 'v1.0', k, 900, Id=f['id']), n)
            except RuntimeError as x: print(n, str(x)[:200])


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'check')
