import math,os,re,json,sqlite3,secrets,unicodedata,getpass,sys,uuid
from datetime import datetime,timedelta
from functools import wraps
import openpyxl
from flask import Flask,g,request,session,redirect,abort,render_template_string,send_from_directory,send_file,flash
from werkzeug.security import generate_password_hash as H,check_password_hash as C

BASE=os.path.dirname(os.path.abspath(__file__));DB=os.path.join(BASE,'datos.db');FOTOS=os.path.join(BASE,'fotos');KF=os.path.join(BASE,'clave.txt')
os.makedirs(FOTOS,exist_ok=True)
if not os.path.exists(KF): open(KF,'w').write(secrets.token_hex(32))
app=Flask(__name__)
app.config.update(SECRET_KEY=open(KF).read(),MAX_CONTENT_LENGTH=30*1024*1024,SESSION_COOKIE_SAMESITE='Strict',PERMANENT_SESSION_LIFETIME=timedelta(hours=4))

def db():
    if 'db' not in g:
        g.db=sqlite3.connect(DB,timeout=30);g.db.row_factory=sqlite3.Row
    return g.db
@app.teardown_appcontext
def close(e):
    c=g.pop('db',None)
    if c:c.close()
def init():
    c=sqlite3.connect(DB);c.executescript('''
    create table if not exists usuarios(u text primary key,h text,rol text);
    create table if not exists fichas(id text primary key,texto text default '');
    create table if not exists datos(ficha text,tipo text,valor text,quien text,cuando text,unique(ficha,tipo,valor));
    create table if not exists vinculos(a text,b text,info text,unique(a,b,info));
    create table if not exists registro(cuando text,u text,accion text);''');c.close()

def norm(s): return ''.join(x for x in unicodedata.normalize('NFD',str(s or '')) if not unicodedata.combining(x)).lower().strip()
def clave(s):
    t=str(s or '').strip();m=re.match(r'\+?(\d{9,15})',t)
    return re.sub(r'^51(?=9\d{8}$)','',m[1]) if m else norm(t)
def ahora(): return datetime.now().strftime('%Y-%m-%d %H:%M')
def log(c,u,a): c.execute('insert into registro values(?,?,?)',(ahora(),u,a))

def dato(c,f,tipo,v,u):
    v=str(v or '').strip()
    if not v:return
    if c.execute('insert or ignore into datos values(?,?,?,?,?)',(f,tipo,v,u,ahora())).rowcount and tipo!='foto':
        c.execute('update fichas set texto=texto||? where id=?',(' '+norm(v),f))
def ficha(c,s,u):
    k=clave(s)
    if not k:return None
    c.execute('insert or ignore into fichas(id) values(?)',(k,));dato(c,k,'nombre',s,u);return k

def importar(c,archivo,u):
    wb=openpyxl.load_workbook(archivo,read_only=True,data_only=True);n=0
    for ws in wb:
        filas=ws.iter_rows(values_only=True);cab=[norm(x) for x in next(filas,[])]
        for fila in filas:
            f=[(h,str(v).strip()) for h,v in zip(cab,fila) if v is not None]
            col=lambda rx:next((v for h,v in f if re.search(rx,h)),'')
            A,B=col('^entidad a'),col('^entidad b')
            if A and B:
                a,b=ficha(c,A,u),ficha(c,B,u)
                if not a or not b:continue
                info=', '.join(x for x in (col('^tipo semantico'),col('^fecha'),col('^valor de etiqueta').replace(B,'').strip()) if x)
                c.execute('insert or ignore into vinculos values(?,?,?)',(a,b,info));n+=1;continue
            k=ficha(c,col('^etiqueta|numero|telefono|celular') or col('^identidad|nombre|alias'),u)
            if not k:continue
            dato(c,k,'nombre',col('^identidad|nombre'),u);dato(c,k,'alias',col('alias'),u)
            for h,v in f:
                if re.search('descripcion|banda|organiza|nota|fuente',h):dato(c,k,'nota',h+': '+v,u)
            n+=1
    return n

def acceso(*roles):
    def d(fn):
        @wraps(fn)
        def w(*a,**k):
            r=db().execute('select rol from usuarios where u=?',(session.get('u'),)).fetchone()
            if not r:return redirect('/entrar')
            session['rol']=r['rol']
            if roles and r['rol'] not in roles:abort(403)
            return fn(*a,**k)
        return w
    return d
@app.before_request
def csrf():
    session.setdefault('t',secrets.token_hex(16))
    if request.method=='POST' and request.form.get('t')!=session['t']:abort(400)

CSS='''<!doctype html><html lang=es><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>DIVREINT La Libertad</title><link rel=icon href=/buho>
<style>:root{color-scheme:dark}body{margin:0;font:16px system-ui,sans-serif;background:#06122b;color:#eef3ff}
nav{display:flex;gap:18px;flex-wrap:wrap;padding:14px 20px;background:#0a1c3f;border-bottom:3px solid #d9a93a}nav b{color:#f2c65a;margin-right:auto}a{color:#f2c65a}
main{max-width:920px;margin:auto;padding:20px}.hero{width:100%;border-radius:10px}
input,select,textarea,button{font:inherit;color:inherit;background:#0e2247;border:1px solid #38558f;border-radius:6px;padding:10px;box-sizing:border-box;max-width:100%}
button{background:#d9a93a;color:#06122b;border:0;font-weight:700;cursor:pointer}form{display:flex;gap:8px;flex-wrap:wrap;margin:14px 0}.q input{flex:1;font-size:1.25rem}
section{background:#0e2247;border-left:4px solid #d9a93a;border-radius:8px;padding:14px;margin:12px 0;overflow-wrap:anywhere}small{color:#a9bbde}section img{max-width:220px;margin:6px}
body{background:radial-gradient(circle at 50% -10%,#163a75,#06122b 60%) fixed}
body:after{content:"";position:fixed;inset:80px 0 0;background:url(/buho) center/min(520px,80vw) no-repeat;opacity:.07;pointer-events:none;mix-blend-mode:screen}
nav{position:sticky;top:0;z-index:2;align-items:center;box-shadow:0 4px 20px #0008}nav img{width:46px;border-radius:10px}nav b{font-size:1.25rem;letter-spacing:.5px}
nav a{text-decoration:none;padding:8px 14px;border:1px solid #d9a93a66;border-radius:20px}nav a:hover,button:hover{filter:brightness(1.25)}
section{border:1px solid #d9a93a55;border-left:6px solid #d9a93a;box-shadow:0 8px 28px #0007;background:#0e2247e8;padding:20px}
section h2{margin:0;font-size:2rem;color:#f2c65a}h3{margin:4px 0 12px;font-size:1.25rem}.q input{border:2px solid #d9a93a;border-radius:30px;padding:14px 22px}.q button{border-radius:30px;padding:0 30px}
.k{display:flex;gap:12px;flex-wrap:wrap;margin:16px 0}.k div{flex:1;min-width:140px;text-align:center;background:#0e2247;border-top:3px solid #d9a93a;border-radius:8px;padding:12px}.k strong{display:block;font-size:1.9rem;color:#f2c65a}
summary{cursor:pointer;padding:6px 0;color:#f2c65a}section img{border:2px solid #d9a93a;border-radius:10px}</style>'''
def pagina(cuerpo,**k):
    nav='''{% if session.u %}<nav><img src=/buho alt=Búho><b>DIVREINT La Libertad · Delta 07</b><a href=/>Consultar</a>{% if session.rol!='consulta' %}<a href=/subir>Subir Excel</a>{% endif %}{% if session.rol=='admin' %}<a href=/admin>Administrar</a>{% endif %}<a href=/salir>Salir</a></nav>{% endif %}<main>{% for m in get_flashed_messages() %}<section>{{m}}</section>{% endfor %}'''
    return render_template_string(CSS+nav+cuerpo+'</main>',**k)
T='<input type=hidden name=t value="{{session.t}}">'
fallos={}

@app.route('/entrar',methods=['GET','POST'])
def entrar():
    if request.method=='POST':
        u=request.form['u'].strip();n,hasta=fallos.get(u,(0,datetime.min))
        r=db().execute('select * from usuarios where u=?',(u,)).fetchone()
        if n>=5 and datetime.now()<hasta:flash('Demasiados intentos. Espera 10 minutos.')
        elif r and C(r['h'],request.form['p']):
            fallos.pop(u,None);session.clear();session.permanent=True;session.update(u=u,rol=r['rol'],t=secrets.token_hex(16));log(db(),u,'ingreso');db().commit();return redirect('/')
        else:fallos[u]=(n+1,datetime.now()+timedelta(minutes=10));flash('Usuario o contraseña incorrectos.')
    return pagina('<img class=hero src=/portada alt="DIVREINT"><form method=post>'+T+'<input name=u placeholder=Usuario required><input name=p type=password placeholder=Contraseña required><button>Ingresar</button></form>')
@app.route('/buho')
def buho(): return send_file(os.path.join(BASE,'buho.webp'))
@app.route('/portada')
def portada(): return send_file(os.path.join(BASE,'Sistema de Consulta Telefónica DIVREINT.webp'))
@app.route('/salir')
def salir(): session.clear();return redirect('/entrar')

@app.route('/')
@acceso()
def inicio():
    q=request.args.get('q','').strip();res=[];c=db()
    total=c.execute('select count(*) from fichas').fetchone()[0]
    if q:
        n=norm(q)
        if re.fullmatch(r'[\d\s+-]+',n):n=clave(re.sub(r'\D','',n)) or n
        for r in c.execute('select id from fichas where instr(id,?) or instr(texto,?) order by id=? desc limit 30',(n,n,n)).fetchall():
            i=r['id']
            res.append(dict(id=i,d=c.execute('select * from datos where ficha=?',(i,)).fetchall(),
              v=c.execute('select b k,info from vinculos where a=? union select a,info from vinculos where b=?',(i,i)).fetchall()))
        log(c,session['u'],'consulta: '+q);c.commit()
    return pagina('''<form class=q><input name=q value="{{q}}" placeholder="Número, nombre o alias" autofocus><button>Consultar</button></form>
{% if not q %}<div class=k><div><strong>{{total}}</strong>fichas</div><div><strong>{{nv}}</strong>vinculaciones</div><div><strong>{{nf}}</strong>fotos</div></div><img class=hero src=/portada alt=DIVREINT>{% else %}<small>{{res|length}} resultados (máximo 30)</small>{% endif %}
{% for f in res %}<section><h2>📞 {{f.id}}</h2>{% for d in f.d if d.tipo=='nombre' and d.valor.split()|length>1 %}<h3>{{d.valor.split(' ',1)[1] if d.valor.split()[0].isdigit() else d.valor}}</h3>{% endfor %}{% for d in f.d %}{% if d.tipo=='foto' %}<img src="/foto/{{d.valor}}" alt=Foto>{% else %}<div>{{d.tipo}}: {{d.valor}} <small>({{d.quien}}, {{d.cuando}})</small></div>{% endif %}{% endfor %}
{% if f.v %}<p><a href="/red/{{f.id|urlencode}}"><b>🕸 Ver mapa de simétricos</b></a></p><details><summary>Simétricos ({{f.v|length}})</summary>{% for v in f.v %}<div><a href="/?q={{v.k|urlencode}}">{{v.k}}</a> <small>{{v.info}}</small></div>{% endfor %}</details>{% endif %}
{% if session.rol!='consulta' %}<details><summary>Agregar simétricos de este número</summary><form method=post action=/simetricos>'''+T+'''<input type=hidden name=id value="{{f.id}}"><textarea name=lista rows=5 style="width:100%" placeholder="Un número por línea; el nombre agendado puede ir después" required></textarea><button>Guardar simétricos</button></form></details><details><summary>Agregar información</summary><form method=post action=/agregar enctype=multipart/form-data>'''+T+'''<input type=hidden name=id value="{{f.id}}">
<select name=tipo><option>nombre<option>alias<option>organizacion<option>nota<option>fuente</select><input name=valor placeholder=Dato><input type=file name=foto accept="image/jpeg,image/png"><button>Guardar</button></form></details>{% endif %}</section>{% endfor %}
{% if session.rol!='consulta' %}<details><summary>Registrar número nuevo</summary><form method=post action=/agregar>'''+T+'''<input name=id placeholder=Número required><input type=hidden name=tipo value=nota><input name=valor placeholder="Nota y fuente"><button>Registrar</button></form></details>{% endif %}''',q=q,res=res,total=total,nv=c.execute('select count(*) from vinculos').fetchone()[0],nf=c.execute("select count(*) from datos where tipo='foto'").fetchone()[0])

def vecinos(c,i): return {r[0] for r in c.execute('select b from vinculos where a=? union select a from vinculos where b=?',(i,i))}-{i}
def nombre(c,i):
    for r in c.execute("select valor from datos where ficha=? and tipo in ('nombre','alias')",(i,)):
        v=re.sub(r'^\+?\d{9,15}\s*','',r[0]).strip()
        if v:return v
    return ''

@app.route('/red/<path:i>')
@acceso()
def red(i):
    c=db();V=vecinos(c,i);L=[]
    for k in V:
        otros=vecinos(c,k)-{i}
        L.append(dict(k=k,n=nombre(c,k),sim=[(o,nombre(c,o)) for o in sorted(vecinos(c,k))],com=sorted(otros&V),mas=len(otros-V)))
    L.sort(key=lambda x:(-len(x['com']),x['k']));top=L[:36];pos={}
    for j,x in enumerate(top):
        an=2*math.pi*j/max(len(top),1);r=390 if j%2 else 300
        pos[x['k']]=(round(500+r*math.cos(an)),round(450+r*math.sin(an)))
    lineas=[(pos[x['k']],pos[o]) for x in top for o in x['com'] if o in pos and x['k']<o]
    log(c,session['u'],'mapa: '+i);c.commit()
    return pagina("""<h2>Red de {{i}} {{nom}}</h2><p><small>{{L|length}} simétricos. En dorado: los que además son simétricos entre sí (⭐ en la lista). El mapa muestra hasta 36; toca un número para abrir su red.</small></p>
<div style="overflow:auto"><svg viewBox="0 0 1000 900" style="width:100%;min-width:700px" font-size="13" text-anchor="middle">
{% for x in top %}<line x1=500 y1=450 x2="{{pos[x.k][0]}}" y2="{{pos[x.k][1]}}" stroke="#4a68a8"/>{% endfor %}
{% for a,b in lineas %}<line x1="{{a[0]}}" y1="{{a[1]}}" x2="{{b[0]}}" y2="{{b[1]}}" stroke="#d9a93a" stroke-width="2"/>{% endfor %}
{% for x in top %}<a href="/red/{{x.k|urlencode}}"><circle cx="{{pos[x.k][0]}}" cy="{{pos[x.k][1]}}" r="11" fill="{{'#f2c65a' if x.com else '#7ea2e8'}}"/><text x="{{pos[x.k][0]}}" y="{{pos[x.k][1]+25}}" fill="#eef3ff">{{x.k}}</text><text x="{{pos[x.k][0]}}" y="{{pos[x.k][1]+39}}" fill="#a9bbde">{{x.n[:22]}}</text></a>{% endfor %}
<circle cx=500 cy=450 r=30 fill="#d9534f"/><text x=500 y=500 fill="#fff" font-size="17">{{i}}</text></svg></div>
{% for x in L %}<section><a href="/red/{{x.k|urlencode}}"><b>{{x.k}}</b></a> {{x.n}} <small><a href="/?q={{x.k|urlencode}}">Ver ficha</a></small><details><summary>Sus simétricos ({{x.sim|length}})</summary>{% for o,n in x.sim %}<div><a href="/red/{{o|urlencode}}">{{o}}</a> {{n}}{% if o in x.com %} ⭐{% endif %}</div>{% endfor %}</details></section>{% endfor %}""",i=i,nom=nombre(c,i),L=L,top=top,pos=pos,lineas=lineas)

@app.post('/simetricos')
@acceso('admin','editor')
def simetricos():
    c=db();u=session['u'];i=request.form['id'];n=0;mal=0
    if not c.execute('select 1 from fichas where id=?',(i,)).fetchone():abort(400)
    for linea in request.form['lista'].splitlines():
        if not linea.strip():continue
        m=re.match(r'\s*\+?((?:\d[ -]?){8,14}\d)\s*(.*)',linea)
        if not m:mal+=1;continue
        k=clave(re.sub(r'\D','',m[1]))
        if k==i:continue
        c.execute('insert or ignore into fichas(id) values(?)',(k,));dato(c,k,'nombre',(k+' '+m[2]).strip(),u)
        if not c.execute('select 1 from vinculos where (a=? and b=?) or (a=? and b=?)',(i,k,k,i)).fetchone():
            c.execute('insert into vinculos values(?,?,?)',(i,k,'Simétrico'));n+=1
    log(c,u,f'agregó {n} simétricos a {i}');c.commit()
    flash(f'{n} simétricos nuevos.'+(f' {mal} líneas no se reconocieron.' if mal else ''));return redirect('/?q='+i)

@app.post('/agregar')
@acceso('admin','editor')
def agregar():
    c=db();u=session['u'];v=request.form.get('valor','');tipo=request.form['tipo']
    if tipo not in ('nombre','alias','organizacion','nota','fuente'):abort(400)
    k=clave(request.form['id'])
    if not c.execute('select 1 from fichas where id=?',(k,)).fetchone():k=ficha(c,request.form['id'],u)
    if not k:abort(400)
    dato(c,k,tipo,v,u);p=request.files.get('foto')
    if p and p.filename:
        ext=os.path.splitext(p.filename)[1].lower()
        if ext in ('.jpg','.jpeg','.png'):
            nom=uuid.uuid4().hex+ext;p.save(os.path.join(FOTOS,nom));dato(c,k,'foto',nom,u)
        else:flash('La foto debe ser JPG o PNG.')
    log(c,u,'agregó en '+k);c.commit();return redirect('/?q='+k)
@app.route('/foto/<n>')
@acceso()
def foto(n): return send_from_directory(FOTOS,n)

@app.route('/subir',methods=['GET','POST'])
@acceso('admin','editor')
def subir():
    if request.method=='POST':
        for a in request.files.getlist('x'):
            c=db()
            try:n=importar(c,a,session['u']);log(c,session['u'],'importó '+a.filename);c.commit();flash(f'{a.filename}: {n} filas procesadas.')
            except Exception:c.rollback();flash(f'No se pudo leer {a.filename}. Usa formato .xlsx')
    return pagina('<h2>Subir Excel</h2><form method=post enctype=multipart/form-data>'+T+'<input type=file name=x accept=.xlsx multiple required><button>Cargar a la base</button></form>')

@app.route('/admin',methods=['GET','POST'])
@acceso('admin')
def admin():
    c=db()
    if request.method=='POST':
        u,p,rol=request.form['u'].strip(),request.form['p'],request.form['rol']
        if u==session['u']:flash('No puedes cambiar tu propio usuario aquí.')
        elif rol=='eliminar':c.execute('delete from usuarios where u=?',(u,))
        elif len(p)<10 or rol not in ('consulta','editor','admin'):flash('La contraseña necesita al menos 10 caracteres.')
        else:c.execute('insert or replace into usuarios values(?,?,?)',(u,H(p),rol));flash('Usuario guardado.')
        log(c,session['u'],f'usuario {u}: {rol}');c.commit()
    return pagina('''<h2>Usuarios</h2><form method=post>'''+T+'''<input name=u placeholder=Usuario required><input name=p type=password placeholder="Contraseña (10 o más)"><select name=rol><option>consulta<option>editor<option>admin<option>eliminar</select><button>Guardar</button></form>
{% for x in us %}<div>{{x.u}} <small>{{x.rol}}</small></div>{% endfor %}<p><a href=/respaldo>Descargar respaldo de la base</a></p><h2>Actividad reciente</h2>{% for r in reg %}<div><small>{{r.cuando}}</small> {{r.u}}: {{r.accion}}</div>{% endfor %}''',
      us=c.execute('select * from usuarios').fetchall(),reg=c.execute('select * from registro order by rowid desc limit 100').fetchall())
@app.route('/respaldo')
@acceso('admin')
def respaldo(): return send_file(DB,as_attachment=True,download_name='respaldo_'+datetime.now().strftime('%Y%m%d')+'.db')

init()
if __name__=='__main__':
    c=sqlite3.connect(DB)
    if not c.execute("select 1 from usuarios where rol='admin'").fetchone():
        print('Crea el usuario administrador');u=input('Usuario: ').strip();p=''
        while len(p)<10:p=getpass.getpass('Contraseña (10 o más, no se ve al escribir): ')
        c.execute('insert or replace into usuarios values(?,?,?)',(u,H(p),'admin'));c.commit()
    c.close()
    from waitress import serve
    red='--red' in sys.argv
    print('Abre http://localhost:8000'+('  (desde otros equipos: http://IP-DE-ESTA-PC:8000)' if red else ''))
    serve(app,host='0.0.0.0' if red else '127.0.0.1',port=8000)
