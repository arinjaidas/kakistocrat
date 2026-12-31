"""The layout of the blog, thekakisto.wordpress.com, in the same design as the data site: each article's words sit inside its picture's own colour.
Usage, after a build:  python3 scripts/blog.py <folder>
Writes header.html, footer.html, home.html, single.html and article-<colour>.html, ready to save in WordPress:
  header, footer                 template parts pub/twentytwentyfive//header and //footer
  home                           template pub/twentytwentyfive//home. SAVE IT AGAIN EVERY MORNING, after the new article has its picture: the top four stories and the four figures are written into it
  single, article-<colour>       templates for one article. An article with a picture of its own uses article-<colour>, set in the post's "template" field; `python3 scripts/blog.py template <post>` says which
  python3 scripts/blog.py polish <raw content file> <new file>   the "In short" box and light tables, for an article's own text
WordPress resizes plain pixel type sizes by itself; sizes written as clamp() are left alone, so every size that matters is a clamp()."""
import json,re,os,sys,html
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'));os.chdir(ROOT)
B='https://thekakisto.wordpress.com';D='https://kakistocrat.pages.dev'
INK,SLATE,RED,SUN,RULE,STONE,GRAPH='#15171A','#4A5059','#B42318','#F6B801','#D6D9DE','#F3F5F6','#3A3E44'
J=lambda o:json.dumps(o,ensure_ascii=False,separators=(',',':'))
def css(st):
    o=[];b=st.get('border',{});c=st.get('color',{});s=st.get('spacing',{});t=st.get('typography',{})
    for side in('top','right','bottom','left'):
        if side in b: x=b[side];o+=[f"border-{side}-color:{x['color']}",f"border-{side}-style:solid",f"border-{side}-width:{x['width']}"]
    if 'radius' in b:o.append('border-radius:'+b['radius'])
    if 'text' in c:o.append('color:'+c['text'])
    if 'background' in c:o.append('background-color:'+c['background'])
    for k in('margin','padding'):
        for side in('top','right','bottom','left'):
            if side in s.get(k,{}):o.append(f'{k}-{side}:{s[k][side]}')
    for k,p in(('fontSize','font-size'),('fontWeight','font-weight'),('letterSpacing','letter-spacing'),('lineHeight','line-height')):
        if k in t:o.append(f'{p}:{t[k]}')
    return ';'.join(o)
def cls(st,font=None,extra=()):
    k=list(extra);c=st.get('color',{})
    if 'text' in c:k.append('has-text-color')
    if 'background' in c:k.append('has-background')
    if 'elements' in st:k.append('has-link-color')
    if font:k.append(f'has-{font}-font-family')
    return ' '.join(k)
SANS,SERIF='ibm-plex-sans','newsreader'
link=lambda c,deco='none',hover=None:{'link':{'color':{'text':c},'typography':{'textDecoration':deco},':hover':{'typography':{'textDecoration':'underline'}}}}
def group(inner,st=None,layout=None,tag='div',align=None,font=None,**a):
    st=st or {};o={}
    if tag!='div':o['tagName']=tag
    if align:o['align']=align
    if st:o['style']=st
    if font:o['fontFamily']=font
    o['layout']=layout or {'type':'default'};o.update(a);k=cls(st,font,['wp-block-group']+([f'align{align}'] if align else []));y=css({x:v for x,v in st.items()})
    return f'<!-- wp:group {J(o)} -->\n<{tag} class="{k}"'+(f' style="{y}"' if y else '')+f'>{inner}</{tag}>\n<!-- /wp:group -->'
Z={'margin':{'top':'0','bottom':'0'}}
def p(html,size='16px',w=None,lh='1.5',color=None,font=SANS,links=None,mt='0',mb='0',ls=None):
    t={'fontSize':size,'lineHeight':lh}
    t['fontWeight']=str(w or 400)
    if ls:t['letterSpacing']=ls
    st={'typography':t,'spacing':{'margin':{'top':mt,'bottom':mb}}}
    if color:st['color']={'text':color}
    if links:st['elements']=links
    return f'<!-- wp:paragraph {J({"style":st,"fontFamily":font})} -->\n<p class="{cls(st,font)}" style="{css(st)}">{html}</p>\n<!-- /wp:paragraph -->'
def h(html,lv=2,size='32px',color=INK,mt='0',mb='0',w='500',font=SERIF,lh='1.15',ls='-0.012em',links=None):
    st={'typography':{'fontSize':size,'fontWeight':w,'lineHeight':lh,'letterSpacing':ls},'color':{'text':color},'spacing':{'margin':{'top':mt,'bottom':mb}}}
    if links:st['elements']=links
    o={'style':st,'fontFamily':font}
    if lv!=2:o['level']=lv
    return f'<!-- wp:heading {J(o)} -->\n<h{lv} class="{cls(st,font,["wp-block-heading"])}" style="{css(st)}">{html}</h{lv}>\n<!-- /wp:heading -->'
def button(txt,url,bg=INK,fg='#FFFFFF',fix=None):
    st={'color':{'background':bg,'text':fg},'border':{'radius':'0px'},'typography':{'fontSize':'16px','fontWeight':'600'},'spacing':{'padding':{'top':'12px','bottom':'12px','left':'18px','right':'18px'}}}
    i=f'<!-- wp:button {J({"style":st,"fontFamily":SANS})} -->\n<div class="wp-block-button"><a class="wp-block-button__link has-text-color has-background has-{SANS}-font-family wp-element-button" href="{url}" style="border-radius:0px;color:{fg};background-color:{bg};padding-top:12px;padding-right:18px;padding-bottom:12px;padding-left:18px;font-size:16px;font-weight:600">{txt}</a></div>\n<!-- /wp:button -->'
    return f'<!-- wp:buttons {J({"style":{"layout":{"selfStretch":"fixedNoShrink","flexSize":fix}}})+" " if fix else ""}-->\n<div class="wp-block-buttons">{i}</div>\n<!-- /wp:buttons -->'
def cols(items,gap='30px',pad=None,stack=True):
    st={'spacing':{'blockGap':{'left':gap}}}
    if pad:st['spacing']['padding']=pad
    o={'style':st}
    if not stack:o['isStackedOnMobile']=False
    y=css({'spacing':{'padding':pad}}) if pad else ''
    s=f'<!-- wp:columns {J(o)} -->\n<div class="wp-block-columns{"" if stack else " is-not-stacked-on-mobile"}"'+(f' style="{y}"' if y else '')+'>'
    for w,inner in items: s+=f'<!-- wp:column {J({"width":w})} -->\n<div class="wp-block-column" style="flex-basis:{w}">{inner}</div>\n<!-- /wp:column -->' if w else f'<!-- wp:column -->\n<div class="wp-block-column">{inner}</div>\n<!-- /wp:column -->'
    return s+'</div>\n<!-- /wp:columns -->'
wide={'type':'constrained','contentSize':'1200px','wideSize':'1200px'}
def band(inner,bg=None,fg=None,top='36px',bot='44px',tag='div',border=None):
    st={'spacing':{'padding':{'top':top,'bottom':bot,'left':'20px','right':'20px'},'margin':{'top':'0','bottom':'0'}}}
    if bg or fg:st['color']={**({'background':bg} if bg else {}),**({'text':fg} if fg else {})}
    if border:st['border']=border
    return group(inner,st,wide,tag,'full',SANS)
title=lambda size,lv=2,lh='1.14',ls='-0.013em',lk=True,mt='0':f'<!-- wp:post-title {J({"level":lv,"isLink":lk,"style":{"typography":{"fontSize":size,"fontWeight":"500","lineHeight":lh,"letterSpacing":ls},"elements":link(INK),"spacing":{"margin":{"top":mt,"bottom":"0"}}},"fontFamily":SERIF})} /-->'
excerpt=lambda size,n,color=GRAPH,font=SANS,mt='8px':f'<!-- wp:post-excerpt {J({"moreText":"","excerptLength":n,"style":{"typography":{"fontSize":size,"fontWeight":"400","lineHeight":"1.48"},"color":{"text":color},"spacing":{"margin":{"top":mt,"bottom":"0"}}},"fontFamily":font})} /-->'
date=lambda f='j F Y',size='14.5px':f'<!-- wp:post-date {J({"format":f,"style":{"typography":{"fontSize":size,"fontWeight":"400"},"color":{"text":SLATE},"spacing":{"margin":{"top":"0","bottom":"0"}}},"fontFamily":SANS})} /-->'
terms=f'<!-- wp:post-terms {J({"term":"category","style":{"typography":{"fontSize":"14.5px","fontWeight":"600"},"elements":link(RED),"spacing":{"margin":{"top":"0","bottom":"0"}}},"fontFamily":SANS})} /-->'
def image(ratio='5/4',lk=True): return f'<!-- wp:post-featured-image {J({"isLink":lk,"aspectRatio":ratio,"scale":"cover","style":{"spacing":{"margin":{"top":"0","bottom":"0"}},"border":{"radius":"0px"}}})} /-->'
meta=lambda:group(terms+date(),{'spacing':{'blockGap':'10px','margin':{'top':'10px'}}},{'type':'flex','flexWrap':'wrap'})
qid=[200]
def query(inner,n,off=0,layout=None,gap='0',tax=None,inherit=False):
    qid[0]+=1;q={"perPage":n,"pages":0,"offset":off,"postType":"post","order":"desc","orderBy":"date","author":"","search":"","exclude":[],"sticky":"exclude","inherit":inherit}
    if tax:q['taxQuery']=tax
    a={"style":{"spacing":{"blockGap":gap}}}
    if layout:a['layout']=layout
    return f'<!-- wp:query {J({"queryId":qid[0],"query":q})} -->\n<div class="wp-block-query"><!-- wp:post-template {J(a)} -->\n{inner}\n<!-- /wp:post-template --></div>\n<!-- /wp:query -->'
nb=lambda s:s.replace(' ','&nbsp;')
COLOURS={'#79C6F0':'sky','#FF9DB4':'pink','#2556D6':'blue','#0F7953':'green','#FF8A3D':'orange','#F6B801':'gold'}
on=lambda bg:'#FFFFFF' if bg.upper() in('#2556D6','#0F7953','#15171A') else INK
esc=lambda s:html.escape(s,quote=False)
WIDEONLY=lambda px:f'clamp(0px, calc((100vw - 900px) * 999), {px}px)'  # shown on a computer, takes no room on a phone
img=lambda src,alt,url=None,w=None,align=None,eager=False:f'<!-- wp:image {J({**({"width":w} if w else {}),"sizeSlug":"full","linkDestination":"custom" if url else "none",**({"align":align} if align else {}),"style":{"spacing":{"margin":{"top":"0","bottom":"0"}}}})} -->\n<figure class="wp-block-image{" align"+align if align else ""} size-full{" is-resized" if w else ""}" style="margin-top:0;margin-bottom:0">'+(f'<a href="{url}">' if url else '')+f'<img src="{src}" alt="{html.escape(alt)}"'+(f' style="width:{w}"' if w else '')+'/>'+('</a>' if url else '')+'</figure>\n<!-- /wp:image -->'
def flex(inner,gap='14px',wrap='wrap',just=None,st=None,valign='center',**k): return group(inner,{**(st or {}),'spacing':{**((st or {}).get('spacing',{})),'blockGap':gap}},{'type':'flex','flexWrap':wrap,'verticalAlignment':valign,**({'justifyContent':just} if just else {})},**k)
def ccol(w,inner,st=None,valign=None):  # a column with a colour of its own
    st=st or {};o={**({'verticalAlignment':valign} if valign else {}),**({'width':w} if w else {}),**({'style':st} if st else {})};y=css(st)+((';' if st else '')+f'flex-basis:{w}' if w else '')
    return f'<!-- wp:column {J(o)} -->\n<div class="{cls(st,None,["wp-block-column"]+([f"is-vertically-aligned-{valign}"] if valign else []))}"'+(f' style="{y}"' if y else '')+f'>{inner}</div>\n<!-- /wp:column -->'
def ccols(inner,gap,valign=None):
    o={**({'verticalAlignment':valign} if valign else {}),'style':{'spacing':{'blockGap':{'top':'20px','left':gap}}}}
    return f'<!-- wp:columns {J(o)} -->\n<div class="wp-block-columns{" are-vertically-aligned-"+valign if valign else ""}">{inner}</div>\n<!-- /wp:columns -->'
DOORS=[('Today',D+'/desk/'),('Government',D+'/government/'),('Industry',D+'/industry/'),('States',D+'/states/'),('Economy',D+'/economy/'),('Money and markets',D+'/markets/'),('Daily life',D+'/daily-life/'),('World',D+'/world/'),('Articles',D+'/archive/'),('All data',D+'/explore/')]
PICKS=[('Magazine',D+'/magazine/'),('Ten charts',D+'/magazine/#ten-charts'),('Series',D+'/series/'),('Game',D+'/guess/'),('Beat the RBI',D+'/beat-the-rbi/'),('Quiz',D+'/quiz/')]
TAG='India’s economy, explained with the official numbers'
def header():
    name=flex(img(D+'/brand/mark-tight.svg','',D+'/','26px').replace('"style":{"spacing"','"style":{"layout":{"selfStretch":"fixedNoShrink","flexSize":"26px"},"spacing"',1)+p(f'<a href="{D}/">{nb("The Kakistocrat")}</a>','clamp(21px, 6vw, 29px)',500,'1.1',INK,SERIF,link(INK),ls='-0.022em'),'9px','nowrap')
    left=flex(name+p(TAG,WIDEONLY(15.5),400,'1.35',INK),'0 22px','wrap')
    right=button(nb('Sunday email'),B+'/join/',fix='122px').replace('"left":"18px","right":"18px"','"left":"12px","right":"12px"').replace('padding-right:18px','padding-right:12px').replace('padding-left:18px','padding-left:12px').replace('font-size:16px','font-size:15.5px').replace('"fontSize":"16px"','"fontSize":"15.5px"')
    top=band(flex(left+right,'10px','nowrap','space-between'),SUN,INK,'11px','11px')
    row=lambda xs,c:p('&nbsp;&nbsp;&nbsp; '.join(f'<a href="{u}">{nb(t)}</a>' for t,u in xs),'clamp(15px, 1.18vw, 15.2px)',600,'2.3',links=link(c))
    return top+'\n'+band(flex(row(DOORS+[('Search',D+'/archive/')],INK)+row(PICKS,RED),'0 20px','wrap','space-between'),'#FFFFFF',INK,'4px','4px',border={'bottom':{'color':INK,'width':'1px','style':'solid'}})
def footer():
    L=lambda t,xs:h(t,3,'17px',font=SANS,w='600',ls='0',mb='8px')+''.join(p(f'<a href="{u}">{n}</a>','15.5px',None,'2',links=link(GRAPH)) for n,u in xs)
    one=flex(img(D+'/brand/mark-tight.svg','',D+'/','26px')+p(nb('The Kakistocrat'),'clamp(28px, 2.4vw, 30px)',500,'1.1',font=SERIF,ls='-0.022em'),'9px','nowrap')+p(TAG+'. Written by Arinjai Das.','16px',None,'1.5',GRAPH,mt='12px')+p('Follow: <a href="https://t.me/kakistocrat_india">Telegram</a> &nbsp; <a href="https://www.instagram.com/thekakistocrat/">Instagram</a> &nbsp; <a href="https://www.linkedin.com/company/the-kakistocrat/">LinkedIn</a> &nbsp; <a href="https://x.com/theKakistocrat">X</a>','16px',None,'2',INK,links=link(INK,'underline'),mt='6px',mb='14px')+button('Get the Sunday email',B+'/join/')
    a=[('All articles, with search',D+'/archive/'),('Series',D+'/series/'),('Stories I’m following',D+'/following/'),('Explainers',B+'/explainers/'),('Research',B+'/research-library/'),('Magazine',D+'/magazine/'),('Economy in ten charts',D+'/magazine/#ten-charts'),('Beat the RBI',D+'/beat-the-rbi/'),('Weekly quiz',D+'/quiz/')]
    m=[('About',B+'/about/'),('Contact',B+'/contact/'),('Corrections and methods',B+'/corrections-and-methodology/'),('RSS',D+'/feed.xml')]
    return band(cols([('34%',one),('22%',L('Subjects',[x for x in DOORS if x[0]!='Articles'])),('22%',L('Read and play',a)),('22%',L('About the site',m))],'36px'),'#FFFFFF',INK,'36px','44px',border={'top':{'color':INK,'width':'1px','style':'solid'}})
ruled=lambda t,mt='0':group(h(t,2,'19px',font=SANS,w='600',ls='0'),{'border':{'bottom':{'color':INK,'width':'2px','style':'solid'}},'spacing':{'padding':{'bottom':'9px'},'margin':{'top':mt}}})
rowline=lambda inner,pad='14px':group(inner,{'border':{'bottom':{'color':RULE,'width':'1px','style':'solid'}},'spacing':{'padding':{'top':pad,'bottom':pad},'blockGap':'5px'}},{'type':'flex','orientation':'vertical'})
more=lambda t,u,c=INK:p(f'<a href="{u}">{t}</a>','16px',600,'1.5',links=link(c,'underline'),mt='14px')
REAL={'include':{'post_tag':[10544,651771]}}  # articles proper: the Sunday email and notices carry neither tag
TP=lambda s,t:f'<!-- wp:template-part {{"slug":"{s}","theme":"pub/twentytwentyfive","tagName":"{t}"}} /-->'
def tile(t,u,d,bg,fg,size='25px'): return group(h(f'<a href="{u}">{t}</a>',3,size,fg,links=link(fg))+p(d,'15.5px',None,'1.45',fg,mt='7px'),{'color':{'background':bg,'text':fg},'spacing':{'padding':{'top':'18px','bottom':'20px','left':'18px','right':'18px'}}})
SERIES=[('The Dry Year','series-the-dry-year','When the rain fails: who pays, and does it reach your plate?','#F6B801',INK),('Two Big Deals','series-two-big-deals','India’s agreements with America and Europe: what is signed, what is not, and who gains.','#0F7953','#FFFFFF'),('The 2026 oil shock','series-the-2026-oil-shock','How a spike in crude ran through inflation, fuel taxes, the RBI and the rupee.','#79C6F0',INK),('Testing India’s subsidies','series-testing-indias-subsidies','What each subsidy should be made to deliver: chips, minerals, solar, fertiliser.','#FF9DB4',INK),('Reading India’s jobs data','series-reading-indias-jobs-data','What the employment numbers measure, and what they miss.','#FF8A3D',INK)]
def notice(home=False): return band(p(('<strong>The Kakistocrat has moved to <a href="'+D+'/">kakistocrat.pages.dev</a>.</strong> Every article is there, with live figures, charts and a daily game. This older site stays open, and no link has changed.') if home else 'This is the older site. <a href="'+D+'/archive/">Every article is now on the main site</a>, with live figures and charts.','16px',400,'1.5',INK,links=link(INK,'underline')),STONE,INK,'11px','11px',border={'bottom':{'color':RULE,'width':'1px','style':'solid'}})
SUBSCRIBE='<!-- wp:jetpack/subscriptions {"subscribePlaceholder":"Your email address","submitButtonText":"Subscribe","customEmailFieldBackgroundColor":"#FFFFFF","customButtonBackgroundColor":"#B42318","customTextColor":"#FFFFFF","borderRadius":0,"borderWeight":1,"customBorderColor":"#15171A","padding":12,"spacing":8,"fontSize":"14px"} /-->'
def signup(): return band(cols([('52%',h('The week in India’s economy, by email',2,'32px')+p('One email every Sunday: the week’s main point, three numbers and what I published.','17px',None,'1.5',INK,mt='10px')),('48%',SUBSCRIBE)],'40px'),SUN,INK,'34px','36px')
def home():
    F=json.load(open('/tmp/kak-front.json'));lead,*three=F['top']
    def words(a,size,lv,c): return h(f'<a href="{a["url"]}">{esc(a["title"])}</a>',lv,size,c,lh='1.06' if lv==2 else '1.15',ls='-0.022em' if lv==2 else '-0.012em',links=link(c))
    c=on(lead['bg'])
    top=band(ccols(ccol('56%',words(lead,'clamp(34px, 4.2vw, 54px)',2,c)+p(esc(lead['excerpt']),'clamp(18px, 1.6vw, 20.5px)',400,'1.45',c,SERIF,mt='16px')+p(f'{esc(lead["topic"])}, {lead["day"]}','15px',400,'1.4',c,mt='16px'),valign='center')+ccol('44%',img(f'{D}/pic/{lead["pic"]}',lead['alt'],lead['url'],'520px','center') if lead['pic'] else '',valign='center'),'40px','center'),lead['bg'],c,'30px','22px')
    cards=''
    for a in three:
        c=on(a['bg']);cards+=ccol(None,words(a,'clamp(23px, 2vw, 25px)',3,c)+p(f'{esc(a["topic"])}, {a["day"].rsplit(" ",1)[0]}','14.5px',400,'1.4',c,mt='9px')+(img(f'{D}/pic/{a["pic"].replace(".webp","-s.webp")}','',a['url'],'262px','center') if a['pic'] else ''),{'color':{'background':a['bg'],'text':c},'spacing':{'padding':{'top':'18px','bottom':'12px','left':'20px','right':'20px'}}})
    now=band(flex(h('How India’s economy is doing',2,'32px','#FFFFFF')+p(f'<a href="{D}/economy/">See every number</a>','16px',600,'1.5',links=link('#FFFFFF','underline')),'8px 20px','wrap','space-between')+cols([(None,p(f'<b>{esc(n["label"])}</b>','16px',600,'1.4','#FFFFFF',mt='0')+p(f'<a href="{D}{n["url"]}">{n["big"]}</a>','clamp(42px, 4vw, 52px)',500,'1.1',SUN,SERIF,link(SUN),ls='-0.02em')+p(esc(n['say']),'16px',400,'1.5','#E4E6EA',mt='8px')+p(esc(n['what']),'14.5px',400,'1.4','#B5BAC2',mt='6px')) for n in F['nums']],'34px',{'top':'14px'}),INK,'#FFFFFF','34px','38px')
    pic=lambda s,u,t,x,a:cols([('38%',f'<!-- wp:image {J({"sizeSlug":"large","linkDestination":"custom"})} -->\n<figure class="wp-block-image size-large"><a href="{u}"><img src="{s}" alt="{a}"/></a></figure>\n<!-- /wp:image -->'),('62%',h(f'<a href="{u}">{t}</a>',3,'24px',links=link(INK))+p(x,'16px',None,'1.45',GRAPH,mt='6px'))],'16px',stack=False)
    start=band(h('New here? Start with these',2,'32px',mb='20px')+cols([(None,pic(D+'/magazine/latest-small.webp',D+'/magazine/','The magazine','The month in one file, to read or print.','Cover of the latest magazine')),(None,pic(D+'/ten-charts/latest-small.webp',D+'/magazine/#ten-charts','The economy in ten charts','One chart a page, in plain words.','Cover of the latest ten charts')),(None,tile('Beat the RBI',D+'/beat-the-rbi/','Guess the next inflation number',SUN,INK,'24px')+tile('Weekly quiz',D+'/quiz/','Five questions on the news','#FF9DB4',INK,'24px'))],'32px'))
    q=query(rowline(title('22px',3,'1.22')+meta()),8,0,tax=REAL).replace('"exclude":[]','"exclude":'+J([a['id'] for a in F['top']]))
    low=band(cols([('62%',ruled('More articles')+q+more(f'All {F["count"]} articles, with search',D+'/archive/')),('38%',ruled('Series')+''.join(group(tile(t,f'{D}/series/{u.replace("series-","",1)}/',x,bg,fg),{'spacing':{'margin':{'top':'14px'}}}) for t,u,x,bg,fg in SERIES)+more('All series',D+'/series/'))],'48px'),top='10px')
    return TP('header','header')+'\n'+group(notice(True)+top+band(ccols(cards,'28px'),top='26px',bot='40px')+now+start+low+signup(),{'spacing':{'margin':{'top':'0','bottom':'0'},'blockGap':'0'}},{'type':'default'},'main','full')+'\n'+TP('footer','footer')
def article(bg):
    c=on(bg);BODY,TAIL=open('scripts/blog_article_body.html').read().split('\n<!--CUT-->\n');Z0={"margin":{"top":"0","bottom":"0"}}
    T=lambda name,o,size,font,w='400',links=True,**t:f'<!-- wp:{name} {J({**o,"style":{"typography":{"fontSize":size,"fontWeight":w,**t},"color":{"text":c},**({"elements":link(c)} if links else {}),"spacing":Z0},"fontFamily":font})} /-->'
    words=group(T('post-terms',{'term':'category'},'16px',SANS,'600')+T('post-title',{'level':1},'clamp(33px, 4.1vw, 52px)',SERIF,'500',False,lineHeight='1.06',letterSpacing='-0.024em')+T('post-excerpt',{'moreText':'','excerptLength':60},'clamp(18px, 1.6vw, 20.5px)',SERIF,links=False,lineHeight='1.45')
      +flex(p('By','15px',400,'1.4',c)+T('post-author-name',{},'15px',SANS,'600',False)+T('post-date',{'format':'j F Y'},'15px',SANS,links=False)+T('post-terms',{'term':'post_tag','separator':', '},'15px',SANS),'4px 9px'),{'spacing':{'blockGap':'13px'}},{'type':'flex','orientation':'vertical'})
    pic='<!-- wp:post-featured-image '+J({"aspectRatio":"5/4","width":"520px","scale":"cover","align":"center","style":{"spacing":Z0,"border":{"radius":"0px"}}})+' /-->'
    head=band(ccols(ccol('58%',words,valign='center')+ccol('42%',pic,valign='center'),'36px','center'),bg,c,'24px','24px')
    BODY=BODY.replace('"elements":{"link":{"color":{"text":"#15171A"},"typography":{"textDecoration":"underline"}}}','"elements":{"link":{"color":{"text":"#15171A"},"typography":{"textDecoration":"underline"}},"heading":{"color":{"text":"#15171A"},"typography":{"fontWeight":"500","letterSpacing":"-0.012em","lineHeight":"1.18"}}}').replace('"fontSize":"18.5px","fontWeight":"400","lineHeight":"1.65"','"fontSize":"clamp(18.5px, 1.6vw, 20px)","fontWeight":"400","lineHeight":"1.62"').replace('"fontSize":"15px","fontWeight":"700","letterSpacing":"0.08em","textTransform":"uppercase"','"fontSize":"19px","fontWeight":"600"')
    main=band(cols([('72%',BODY),('28%','<!-- wp:template-part {"slug":"side-panel","theme":"pub/twentytwentyfive"} /-->')],'56px'),top='30px',bot='0px')
    return TP('header','header')+'\n'+group(notice()+head+main,{'spacing':{'margin':{'top':'0','bottom':'0'},'blockGap':'0'},'color':{'text':INK}},{'type':'default'},'main','full')+'\n'+TAIL+'\n'+TP('footer','footer')
def polish(t):
    """Raw WordPress content in, raw content out: "In short" and "What this means for you" become boxes, tables get thin grey lines. Words are not touched. Running it twice changes nothing."""
    def box(m):
        gold='short' in m[2].lower();bg=SUN if gold else '#E6F1F8';st={'color':{'background':bg},'spacing':{'padding':{'top':'18px','right':'24px','bottom':'20px','left':'24px'}}}
        return f'<!-- wp:group {J({"style":st,"layout":{"type":"default"}})} -->\n<div class="wp-block-group has-background" style="background-color:{bg};padding-top:18px;padding-right:24px;padding-bottom:20px;padding-left:24px">{m[1]}</div>\n<!-- /wp:group -->'
    t=re.sub(r'(?<!">)(<!-- wp:heading[^>]*-->\s*<h[23][^>]*>\s*(In short|What this means for you)\s*</h[23]>\s*<!-- /wp:heading -->\s*<!-- wp:list[^>]*-->.*?<!-- /wp:list -->)',box,t,flags=re.S)
    def table(m):
        a=json.loads(m[1] or '{}')
        if a.get('style'): return m[0]
        a.update(style={'border':{'width':'1px','color':RULE},'typography':{'fontSize':'16px','lineHeight':'1.4'}},fontFamily=SANS)
        x=m[2].replace('<figure class="wp-block-table','<figure class="wp-block-table has-ibm-plex-sans-font-family',1).replace('"><table','" style="font-size:16px;line-height:1.4"><table',1)
        x=re.sub(r'<table(?: class="([^"]*)")?>',lambda k:f'<table class="{("has-border-color "+(k[1] or "")).strip()}" style="border-color:{RULE};border-width:1px">',x,count=1)
        return f'<!-- wp:table {J(a)} -->{x}'
    return re.sub(r'<!-- wp:table (\{.*?\} )?-->(.*?<!-- /wp:table -->)',table,t,flags=re.S)
if __name__=='__main__':
    own=json.load(open('data/pictures.json'))['posts']
    if sys.argv[1]=='template': r=own.get(sys.argv[2]);print('article-'+COLOURS[r['bg']] if r else '(leave empty)');sys.exit()
    if sys.argv[1]=='polish': t=open(sys.argv[2]).read();n=polish(t);assert re.sub(r'<[^>]+>|\s+','',t)==re.sub(r'<[^>]+>|\s+','',n);open(sys.argv[3],'w').write(n);print('changed' if n!=t else 'nothing to change');sys.exit()
    out=sys.argv[1];os.makedirs(out,exist_ok=True);X={'header':header(),'footer':footer(),'home':home(),'single':article(INK),**{'article-'+n:article(bg) for bg,n in COLOURS.items()}}
    for n,t in X.items():
        for k in('group','columns','column','query'): assert len(re.findall(rf'<!-- wp:{k}[ >]',t))==len(re.findall(rf'<!-- /wp:{k} -->',t)),(n,k)
        assert t.count('<div')==t.count('</div>'),n;open(f'{out}/{n}.html','w').write(t);print(n,len(t.encode()))
