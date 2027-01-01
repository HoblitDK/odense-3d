"""OpenStreetMap for the surroundings (6.4 x 5 km), for what you see from the air beyond the detailed map."""
import requests,sys
s,w,n,e=55.3725,10.315,55.4185,10.43
q=f'''[out:json][timeout:150];(way["building"]({s},{w},{n},{e});relation["building"]({s},{w},{n},{e});way["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|service|living_street|pedestrian|cycleway|motorway_link|trunk_link|primary_link|secondary_link)$"]({s},{w},{n},{e});way["railway"~"rail|light_rail"]({s},{w},{n},{e});way["landuse"]({s},{w},{n},{e});relation["landuse"]({s},{w},{n},{e});way["natural"]({s},{w},{n},{e});relation["natural"]({s},{w},{n},{e});way["leisure"]({s},{w},{n},{e});way["amenity"="parking"]({s},{w},{n},{e});way["waterway"~"river|canal"]({s},{w},{n},{e}););out geom qt;'''
for u in('https://overpass-api.de/api/interpreter','https://overpass.private.coffee/api/interpreter','https://maps.mail.ru/osm/tools/overpass/api/interpreter'):
    try:
        r=requests.post(u,data={'data':q},timeout=170,headers={'User-Agent':'odm-build/1.0'});r.raise_for_status();j=r.json();assert len(j['elements'])>1000;open('data/raw/wide/osm_wide.json','wb').write(r.content);print(u,len(j['elements']),len(r.content)/1e6,'MB');break
    except Exception as x:print(u,repr(x)[:200])
