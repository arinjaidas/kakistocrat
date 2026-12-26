import subprocess, os
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools import subset
N='node_modules/@fontsource-variable/newsreader/files/newsreader-'; P='node_modules/@fontsource/ibm-plex-sans/files/ibm-plex-sans-'
LAT=list(range(0x20,0x7f))+list(range(0xa0,0x100))+[0x131,0x152,0x153,0x2c6,0x2da,0x2dc,0x2010,0x2011,0x2012,0x2013,0x2014,0x2018,0x2019,0x201a,0x201c,0x201d,0x201e,0x2022,0x2026,0x2032,0x2033,0x2039,0x203a,0x2044,0x20ac,0x2122,0x2190,0x2191,0x2192,0x2193,0x2212,0x2215,0x2248,0x2264,0x2265]
def go(src,out,uni=LAT,lim=None,drop=()):
    f=TTFont(src)
    if lim: f=instancer.instantiateVariableFont(f,lim)
    if 'gvar' in f: [f['gvar'].variations.setdefault(g,[]) for g in f.getGlyphOrder()]
    o=subset.Options(); o.hinting=False; o.desubroutinize=True; o.layout_features=['kern','liga','tnum','lnum','mark','mkmk','ccmp','locl']; o.flavor='woff2'; o.name_IDs=[0,1,2,3,4,5,6,13,14]; o.notdef_outline=True
    s=subset.Subsetter(o); s.populate(unicodes=[u for u in uni if u not in drop]); s.subset(f); f.flavor='woff2'; f.save('out/'+out); print(out,os.path.getsize('out/'+out))
go(N+'latin-standard-normal.woff2','news-500.woff2',lim={'wght':500,'opsz':(16,72)})
go(N+'latin-standard-normal.woff2','news-500s.woff2',lim={'wght':500,'opsz':40})
go(N+'latin-standard-normal.woff2','news-400.woff2',lim={'wght':400,'opsz':18})
go(N+'latin-standard-italic.woff2','news-400i.woff2',lim={'wght':400,'opsz':18})
E0=sorted(set(TTFont(P+'latin-ext-500-normal.woff2').getBestCmap()))
for w in (400,500,600):
    go(P+f'latin-{w}-normal.woff2',f'plex-{w}.woff2'); go(P+f'latin-ext-{w}-normal.woff2',f'plex-{w}-inr.woff2',[0x20b9]); go(P+f'latin-ext-{w}-normal.woff2',f'plex-{w}-ext.woff2',E0,drop=(0x20b9,))
for w,n in ((500,'500'),(400,'400')): go(N+'latin-ext-standard-normal.woff2',f'news-{n}-ext.woff2',sorted(set(TTFont(N+'latin-ext-standard-normal.woff2').getBestCmap())),lim={'wght':w,'opsz':18 if w==400 else 40})
print('inr in news', 0x20b9 in TTFont(N+'latin-ext-standard-normal.woff2').getBestCmap())
go(N+'latin-ext-standard-normal.woff2','news-500-inr.woff2',[0x20b9],lim={'wght':500,'opsz':40}); go(N+'latin-ext-standard-normal.woff2','news-400-inr.woff2',[0x20b9],lim={'wght':400,'opsz':18})
