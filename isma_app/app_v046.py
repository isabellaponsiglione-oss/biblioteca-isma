import psycopg
from psycopg.rows import dict_row
import requests
from datetime import datetime
import io
import json
import hashlib
import re
from datetime import date, timedelta
from urllib.parse import quote
import streamlit as st
import pandas as pd

st.set_page_config(page_title='Biblioteca ISMA | Prototipo',page_icon='📚',layout='wide')
st.markdown("""<style>
/* Migliora la leggibilità senza modificare la logica delle schede. */
html, body, [class*="css"], [data-testid="stAppViewContainer"] {font-size: 17px;}
[data-testid="stSidebar"] label, [data-testid="stSidebar"] p {font-size: 17px !important;}
[data-testid="stWidgetLabel"] p, [data-testid="stMarkdownContainer"] p {font-size: 16px;}
button, input, textarea, [data-baseweb="select"] {font-size: 16px !important;}
[data-testid="stDataFrame"] {font-size: 15px;}
[data-testid="stSidebar"] {border-right:1px solid #d6dee6;}
[data-testid="stVerticalBlock"] {gap:0.65rem;}
[data-testid="stForm"] {border-radius:10px;padding:1rem;}
[data-testid="stButton"] button {border-radius:7px;}
[data-testid="stMainBlockContainer"] {padding-top:2rem;}

</style>""", unsafe_allow_html=True)
# Credenziali solo nei Secrets Streamlit, mai nel repository.
required = ('SUPABASE_URL', 'SUPABASE_ANON_KEY', 'DATABASE_URL', 'OPERATOR_EMAILS')
if any(k not in st.secrets for k in required):
    st.error('Configurazione incompleta. Occorrono SUPABASE_URL, SUPABASE_ANON_KEY, DATABASE_URL e OPERATOR_EMAILS nei Secrets di questa applicazione.')
    st.stop()

base = str(st.secrets['SUPABASE_URL']).rstrip('/')
api_key = str(st.secrets['SUPABASE_ANON_KEY'])
headers = {'apikey': api_key, 'Content-Type': 'application/json'}
allowed = {str(x).strip().casefold() for x in st.secrets['OPERATOR_EMAILS']}
if not allowed:
    st.error('Elenco operatori autorizzati vuoto.')
    st.stop()

def current_user(token):
    try:
        r = requests.get(base + '/auth/v1/user', headers={**headers, 'Authorization': 'Bearer ' + token}, timeout=10)
        if r.ok:
            return r.json()
    except requests.RequestException:
        pass
    return None

if 'access_token' not in st.session_state:
    st.session_state.access_token = None
user = current_user(st.session_state.access_token) if st.session_state.access_token else None
if not user or str(user.get('email', '')).strip().casefold() not in allowed:
    st.session_state.access_token = None
    st.title('📚 Biblioteca ISMA — Accesso operatori')
    with st.form('operator_login'):
        email = st.text_input('Email operatore').strip()
        password = st.text_input('Password', type='password')
        submitted = st.form_submit_button('Accedi')
    if submitted:
        try:
            r = requests.post(base + '/auth/v1/token?grant_type=password', headers=headers,
                              json={'email': email, 'password': password}, timeout=12)
            payload = r.json()
            token = payload.get('access_token') if r.ok else None
            verified = current_user(token) if token else None
            if verified and str(verified.get('email', '')).strip().casefold() in allowed:
                st.session_state.access_token = token
                st.rerun()
            else:
                st.error('Accesso non autorizzato o credenziali non valide.')
        except (requests.RequestException, ValueError):
            st.error('Autenticazione temporaneamente non disponibile.')
    st.stop()

with st.sidebar:
    st.caption('Operatore: ' + str(user.get('email', '')))
    if st.button('Esci'):
        st.session_state.clear()
        st.session_state.access_token = None
        st.rerun()

# Compatibilita' con la logica della demo: connessione PostgreSQL a ogni operazione.
# Nessun dato bibliografico viene creato automaticamente.
class Row(dict):
    def __getitem__(self, key):
        if isinstance(key, int):
            return list(self.values())[key]
        return super().__getitem__(key)

class Cursor:
    def __init__(self, cursor):
        self.cursor = cursor
    @property
    def rowcount(self):
        return self.cursor.rowcount
    def fetchone(self):
        r = self.cursor.fetchone()
        return Row(r) if r is not None else None
    def fetchall(self):
        return [Row(r) for r in self.cursor.fetchall()]
    def __iter__(self):
        for r in self.cursor:
            yield Row(r)

class Connection:
    def __init__(self):
        self.conn = psycopg.connect(str(st.secrets['DATABASE_URL']), connect_timeout=10,
                                    sslmode='require', row_factory=dict_row)
        try:
            self.conn.execute('SET LOCAL ROLE isma_app')
        except Exception:
            self.conn.close()
            raise
    def __enter__(self):
        return self
    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type:
                self.conn.rollback()
            else:
                self.conn.commit()
        finally:
            self.conn.close()
    def execute(self, sql, params=()):
        # La sintassi della demo SQLite usava ? e alcune stringhe fra doppi apici.
        sql = sql.replace('?', '%s')
        sql = sql.replace('""', "''")
        sql = sql.replace('date(due_date, "+30 days")', "(due_date::date + INTERVAL '30 days')::text")
        return Cursor(self.conn.execute(sql, params))

def connect():
    return Connection()

def fetch(query, params=()):
    with connect() as c:
        return _fetch_frame(c, query, params)

def _fetch_frame(c, query, params):
    cur = c.execute(query, params)
    rows = cur.fetchall()
    names = [d.name for d in cur.cursor.description]
    return pd.DataFrame([dict(r) for r in rows], columns=names)

def execute(query, params=()):
    with connect() as c:
        c.execute(query, params)

def options(query, params=()):
    with connect() as c:
        return [dict(r) for r in c.execute(query, params)]

LABEL_MODELS={
    'Strette':(14.5,53.0,13,5,10.0,10.0,False,4,22,20),
    'Larghe':(23.5,55.0,8,4,10.0,10.0,False,8,36,26),
    'Intermedie':(27.5,36.0,10,2,10.0,10.0,True,5,28,24),
}

def build_labels_pdf(records, width_mm=14.5, height_mm=53, columns=13, rows=5,
                     left_mm=10, top_mm=10, gap_x_mm=0, gap_y_mm=0, label_type='Dorso', model='Strette'):
    """Printable A4 labels. Physical dimensions are provisional until print test."""
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.units import mm
    from reportlab.pdfbase.pdfmetrics import stringWidth
    if not records or min(width_mm,height_mm,columns,rows)<=0 or min(left_mm,top_mm,gap_x_mm,gap_y_mm)<0:
        raise ValueError('Parametri di stampa non validi.')
    _,_,_,_,_,_,horizontal,header_size,letter_size,number_size=LABEL_MODELS[model]
    page_w,page_h=landscape(A4) if horizontal else A4
    output=io.BytesIO();pdf=canvas.Canvas(output,pagesize=(page_w,page_h))
    w,h=width_mm*mm,height_mm*mm
    if (left_mm+columns*width_mm+(columns-1)*gap_x_mm)*mm > page_w+0.01 or (top_mm+rows*height_mm+(rows-1)*gap_y_mm)*mm > page_h+0.01:
        raise ValueError('Le etichette non entrano nel foglio A4. Riduci dimensioni, margini o spazi.')
    base_font='Times-Bold' if model!='Strette' else 'Helvetica-Bold'
    def fit(text,font,size,max_width):
        return min(size,max_width/max(stringWidth(text,font,1),0.01))
    def band(lines,font,size,x,top,bottom):
        if not lines:return
        available=top-bottom
        size=min(size,available/(len(lines)*1.25))
        size=min(fit(line,font,size,w-3) for line in lines)
        step=size*1.17
        y=(top+bottom)/2+(len(lines)-1)*step/2-size*0.34
        pdf.setFont(font,size)
        for line in lines:
            pdf.drawCentredString(x+w/2,y,line);y-=step
    for idx,rec in enumerate(records):
        if idx and idx%(columns*rows)==0:pdf.showPage()
        pos=idx%(columns*rows);col=pos%columns;row=pos//columns
        x=(left_mm+col*(width_mm+gap_x_mm))*mm
        y=page_h-(top_mm+row*(height_mm+gap_y_mm))*mm-h
        pdf.setFillColorRGB(0,0,0);pdf.setStrokeColorRGB(0.35,0.35,0.35);pdf.setLineWidth(0.3)
        pdf.rect(x,y,w,h)
        pdf.line(x,y+h*.83,x+w,y+h*.83);pdf.line(x,y+h*.55,x+w,y+h*.55)
        location=str(rec.get('location') or '').strip()
        parts=location.split('-') if location else ['']
        head=parts[0];nums=parts[1:]
        if not nums: head='';nums=[location]
        if model=='Strette' and len(nums)>2: nums=[nums[0],'-'.join(nums[1:])]
        header=['ISMA-BIBLIOTECA'] if model=='Strette' else ['ISMA','BIBLIOTECA']
        band(header,'Helvetica' if model=='Strette' else base_font,header_size,x,y+h,y+h*.83)
        band([head],base_font,letter_size,x,y+h*.83,y+h*.55)
        bottom=y+h*.15 if label_type=='Inventario' else y
        band(nums,base_font,number_size,x,y+h*.55,bottom)
        if label_type=='Inventario':
            band(['Inv. '+str(rec.get('register_number') or rec.get('sbn_inventory') or '')],'Helvetica',8,x,bottom,y)
    pdf.save();return output.getvalue()

def lookup_isbn(raw):
    """Recupero facoltativo da Open Library; non modifica il database."""
    isbn=re.sub(r'[^0-9Xx]','',raw or '').upper()
    if len(isbn) not in (10,13) or not re.fullmatch(r'[0-9]{9}[0-9X]|[0-9]{13}',isbn):
        raise ValueError('ISBN non valido')
    r=requests.get('https://openlibrary.org/isbn/'+quote(isbn)+'.json',timeout=10)
    if r.status_code==404:return None
    r.raise_for_status()
    data=r.json()
    authors=[]
    for item in data.get('authors',[])[:5]:
        key=item.get('key','')
        if not key.startswith('/authors/'):continue
        try:
            ar=requests.get('https://openlibrary.org'+key+'.json',timeout=5)
            if ar.ok:authors.append(ar.json().get('name',''))
        except requests.RequestException:pass
    publishers=data.get('publishers') or []
    year_match=re.search(r'\b(1[5-9]\d{2}|20\d{2})\b',str(data.get('publish_date','')))
    return {'title':data.get('title',''),'author':', '.join(filter(None,authors)),
            'publisher':publishers[0] if publishers else '',
            'year':int(year_match.group(0)) if year_match else 2026,'isbn':isbn}

def clean(value):
    return (value or '').strip().upper()

def conflict(table, field, value, exclude=None):
    if not clean(value):
        return False
    sql=f"SELECT COUNT(*) FROM {table} WHERE UPPER(TRIM(COALESCE({field}, '')))=?"
    args=[clean(value)]
    if exclude is not None:
        sql+=' AND id<>?'
        args.append(exclude)
    with connect() as c:
        return c.execute(sql,args).fetchone()[0]>0

def book_fields(location,section,group):
    loc=clean(location)
    match=re.fullmatch(r'(.+)-(\d{3})',loc)
    if match and not clean(group):group=match.group(1)
    prefix=loc.split('-')[0] if '-' in loc else ''
    if prefix and re.fullmatch(r'[A-Z]+',prefix):
        if clean(section) and clean(section)!=prefix:
            return None,None,'La sezione non corrisponde alla lettera della collocazione.'
        section=prefix
    return section,group,''

def inventory_warning(register_number, sbn_inventory, register_source, group, exclude=None):
    matches=[]
    with connect() as c:
        if clean(register_number):
            r=c.execute("""SELECT 1 FROM books WHERE UPPER(TRIM(COALESCE(register_number,'')))=?
                AND UPPER(TRIM(COALESCE(register_source,'')))=? AND id<>?
                AND (?='' OR UPPER(TRIM(COALESCE(work_group,'')))<>?) LIMIT 1""",
                (clean(register_number),clean(register_source),exclude or -1,clean(group),clean(group))).fetchone()
            if r: matches.append('numero di registro inventariale (nello stesso registro)')
        if clean(sbn_inventory):
            r=c.execute("""SELECT 1 FROM books WHERE UPPER(TRIM(COALESCE(sbn_inventory,'')))=?
                AND id<>? AND (?='' OR UPPER(TRIM(COALESCE(work_group,'')))<>?) LIMIT 1""",
                (clean(sbn_inventory),exclude or -1,clean(group),clean(group))).fetchone()
            if r: matches.append('inventario SBN')
    return matches

def next_progressive(table, column, parent_field, parent_id):
    with connect() as c:
        values=[r[0] for r in c.execute(f'SELECT {column} FROM {table} WHERE {parent_field}=?',(parent_id,))]
    nums=[int(str(v).strip()) for v in values if v is not None and re.fullmatch(r'\d+',str(v).strip())]
    return f'{max(nums,default=0)+1:03d}'

def issue_duplicate(journal_id, code, location, exclude=None):
    with connect() as c:
        rows=c.execute('SELECT id,journal_id,issue_code,location FROM issues').fetchall()
    for r in rows:
        if exclude is not None and r['id']==exclude:continue
        if clean(code) and r['journal_id']==journal_id and clean(code)==clean(r['issue_code']):return 'ID fascicolo già presente per questa testata.'
        if clean(location) and clean(location)==clean(r['location']):return 'Collocazione del fascicolo già presente.'
    return ''

def article_duplicate(issue_id, code, exclude=None):
    with connect() as c:
        rows=c.execute('SELECT id,issue_id,article_code FROM articles WHERE issue_id=?',(issue_id,)).fetchall()
    return bool(clean(code) and any(r['id']!=exclude and clean(r['article_code'])==clean(code) for r in rows))

def notify_success(message):
    """Show a confirmation after the next Streamlit rerun."""
    st.session_state['isma_success_message'] = message
    if st.session_state.get('in_record46'):
        table, ident = st.session_state['record45']
        st.session_state[f'mode_{table}_{ident}']='Consulta'
        st.session_state['reopen_record46']=True
        st.session_state['in_record46']=False
    st.rerun()

def deletion_ui(table, item_id, label, key, linked=(), soft=False):
    with st.expander('🗑️ Elimina / dismetti la registrazione selezionata'):
        st.warning(f'Operazione riferita a: {label}')
        confirmed=st.checkbox('Confermo di voler procedere',key=f'{key}_confirm')
        if st.button('Conferma eliminazione',disabled=not confirmed,key=f'{key}_delete'):
            blocked=False
            dismesso=False
            with connect() as c:
                # Lock the same resource row used by register_loan.
                c.execute(f'SELECT id FROM {table} WHERE id=? FOR UPDATE',(item_id,)).fetchone()
                if soft and c.execute('SELECT COUNT(*) FROM loans WHERE book_id=? AND returned_at IS NULL',(item_id,)).fetchone()[0]:
                    st.error('Dismissione bloccata: la monografia ha prestiti attivi. Registrare prima la restituzione.')
                    return
                for child,foreign in linked:
                    if c.execute(f'SELECT COUNT(*) FROM {child} WHERE {foreign}=?',(item_id,)).fetchone()[0]:
                        blocked=True
                        break
                if not blocked:
                    if soft and c.execute('SELECT COUNT(*) FROM loans WHERE book_id=?',(item_id,)).fetchone()[0]:
                        c.execute('UPDATE books SET withdrawn=1 WHERE id=?',(item_id,))
                        dismesso=True
                    else:
                        c.execute(f'DELETE FROM {table} WHERE id=?',(item_id,))
            if blocked:
                st.error('Eliminazione bloccata: esistono registrazioni collegate.')
            elif dismesso:
                notify_success('Volume dismesso correttamente. Lo storico dei prestiti è conservato.')
            else:
                st.session_state['in_record46']=False
                st.session_state.pop('record45',None)
                notify_success('Registrazione eliminata correttamente.')


def open_record(table, ident):
    st.session_state['record45']=(table,int(ident))
    st.session_state[f'mode_{table}_{ident}']='Consulta'
    st.session_state['reopen_record46']=True
    st.rerun()

FIELD_LABELS={
 'title':'Titolo','author':'Autore','location':'Collocazione','year':'Anno','number':'Numero','isbn':'ISBN','issn':'ISSN','copies':'Copie','disponibili':'Disponibili','dismesso':'Dismesso','testata':'Testata','name':'Nominativo','first_name':'Nome','last_name':'Cognome','reader_type':'Tipologia utente','course':'Corso','office':'Ufficio','phone':'Telefono','email':'Email','other_contacts':'Altri recapiti','reminders_enabled':'Promemoria email','publisher':'Editore','subject':'Soggetto','classification':'Dewey','section':'Sezione','register_number':'N. registro','sbn_inventory':'Inventario SBN','register_source':'Registro di provenienza','work_group':'Opera multivolume','volume_label':'Volume','withdrawn':'Dismesso','available':'Disponibile','inventory':'Inventario precedente','notes':'Note','journal_code':'Codice testata','subtitle':'Sottotitolo','place':'Luogo','start_year':'Anno inizio','end_year':'Anno fine','issue_code':'Progressivo fascicolo','issue_date':'Data fascicolo','volume':'Volume','pages':'Pagine','conservation':'Conservazione','availability':'Disponibilità','loanable':'Prestabile','conservation_notes':'Note conservazione','article_code':'Progressivo articolo','keywords':'Parole chiave','abstract':'Riassunto','dewey':'Dewey','loan_date':'Data prestito','due_date':'Scadenza','returned_at':'Restituzione','renewals':'Rinnovi','inizio':'Data prestito','prestito':'Data prestito','scadenza':'Scadenza','restituzione':'Restituzione','rinnovi':'Rinnovi','stato':'Stato','utente':'Utente','collocazione':'Collocazione','titolo':'Titolo','autore':'Autore','copie':'Copie','nome':'Nome','cognome':'Cognome','anno':'Anno'}
HIDDEN_FIELDS={'id','book_id','reader_id','journal_id','issue_id','rank','available'}
DATE_FIELDS={'loan_date','due_date','returned_at','inizio','prestito','scadenza','restituzione','data prestito'}
BOOL_FIELDS={'withdrawn','loanable','reminders_enabled','dismesso','prestabile'}
def display_date(value):
    if value is None or value=='': return ''
    try: return date.fromisoformat(str(value)[:10]).strftime('%d/%m/%Y')
    except (ValueError,TypeError): return str(value)
def display_value(field,value):
    if value is None or pd.isna(value): return ''
    if field.casefold() in DATE_FIELDS: return display_date(value)
    if field.casefold() in BOOL_FIELDS: return 'Sì' if bool(value) else 'No'
    return value

def display_frame(rows):
    frame=rows.copy() if isinstance(rows,pd.DataFrame) else pd.DataFrame(rows)
    frame=frame.drop(columns=[c for c in frame.columns if c.casefold() in HIDDEN_FIELDS],errors='ignore')
    for c in frame.columns:
        frame[c]=frame[c].map(lambda v:display_value(c,v))
    return frame.rename(columns=lambda c:FIELD_LABELS.get(c.casefold(),c))

def record_rows(table, rows, prefix):
    if not rows: return
    frame=display_frame(rows)
    # Native dataframe selection is supported by Streamlit >=1.35.
    # Explicit open button avoids accidental navigation on selection.
    event=st.dataframe(frame,hide_index=True,use_container_width=True,on_select='rerun',selection_mode='single-row',key=prefix+'_table')
    indices=event.selection.rows
    if st.button('Apri scheda selezionata',key=prefix+'_open',disabled=not indices):
        if indices and 0<=indices[0]<len(rows): open_record(table,rows[indices[0]]['id'])


def register_loan(table, ident, reader, start):
    field='book_id' if table=='books' else 'issue_id'
    days=30 if table=='books' else 7
    with connect() as c:
        if table=='books':
            c.execute('SELECT pg_advisory_xact_lock(?)',(int(ident),))
        row=c.execute(f'SELECT * FROM {table} WHERE id=? FOR UPDATE',(ident,)).fetchone()
        count=c.execute(f'SELECT COUNT(*) FROM loans WHERE {field}=? AND returned_at IS NULL',(ident,)).fetchone()[0]
        ok=bool(row and (not row['withdrawn'] and row['copies']>count if table=='books' else row['loanable'] and row['availability']=='Disponibile' and not count))
        if not ok: return False
        c.execute(f'INSERT INTO loans({field},reader_id,loan_date,due_date,renewals) VALUES(?,?,?,?,0)',(ident,reader,start.isoformat(),(start+timedelta(days=days)).isoformat()))
    return True

def renew45(ident):
    with connect() as c:
        row=c.execute('SELECT due_date,issue_id FROM loans WHERE id=? AND returned_at IS NULL FOR UPDATE',(ident,)).fetchone()
        if not row: return None
        old=date.fromisoformat(str(row['due_date'])[:10]); days=7 if row['issue_id'] is not None else 30
        new=old+timedelta(days=days)
        c.execute('UPDATE loans SET due_date=?,renewals=renewals+1 WHERE id=?',(new.isoformat(),ident))
    return f'Rinnovo di {days} giorni: {old:%d/%m/%Y} → {new:%d/%m/%Y}'

def loan_form45(table, ident):
    term=st.text_input('Cerca utente per cognome o nome',key='dialog_reader45')
    people=options('SELECT id,name FROM readers WHERE name ILIKE ? OR last_name ILIKE ? ORDER BY name LIMIT 50',('%'+term+'%','%'+term+'%')) if len(term.strip())>=2 else []
    if not people:
        st.info('Nessun utente trovato.' if len(term.strip())>=2 else 'Inserisci almeno due caratteri.'); return
    person=st.selectbox('Utente',people,format_func=lambda r:r['name'])
    start=st.date_input('Data prestito',date.today())
    st.write('Scadenza: '+(start+timedelta(days=30 if table=='books' else 7)).strftime('%d/%m/%Y'))
    if st.button('Registra prestito'):
        try:
            if register_loan(table,ident,person['id'],start): notify_success('Prestito registrato correttamente.')
            else: st.error('Risorsa non disponibile o non prestabile.')
        except psycopg.errors.IntegrityError: st.error('Prestito non registrato: verifica disponibilità e utente.')

@st.dialog('Scheda dettagliata',width='large')
def record_dialog():
    st.session_state['in_record46']=True
    table,ident=st.session_state['record45']
    rows=options(f'SELECT * FROM {table} WHERE id=?',(ident,))
    if not rows:
        st.warning('Scheda non più presente.')
        st.session_state['in_record46']=False
        return
    r=row=rows[0]; chosen=selected={'id':ident}; types=['Quadro Permanente','Frequentatori ISMA','Quadro Permanente Douhet','Studenti Douhet','Docenti Douhet','Altro']
    st.subheader(str(r.get('title') or r.get('name') or r.get('location') or 'Scheda'))
    mode_key=f'mode_{table}_{ident}'
    actions=['Consulta','Modifica scheda','Elimina scheda']+(['Aggiungi fascicolo'] if table=='journals' else ['Aggiungi articolo'] if table=='issues' else [])
    action_cols=st.columns(len(actions)+1)
    for box,action in zip(action_cols,actions):
        if box.button(action,key=f'action46_{table}_{ident}_{action}',use_container_width=True):
            st.session_state[mode_key]=action
    if action_cols[-1].button('Chiudi',key='close_record46',use_container_width=True):
        st.session_state['in_record46']=False
        st.session_state.pop('record45',None)
        st.rerun()
    mode=st.session_state.get(mode_key,'Consulta')
    if mode=='Modifica scheda':
        if table=='books':
            with st.form('edit_book_v02'):
                a,b=st.columns(2)
                with a:
                    title=st.text_input('Titolo',row['title']);author=st.text_input('Autore',row['author'] or '');isbn=st.text_input('ISBN',row['isbn'] or '')
                    publisher=st.text_input('Editore',row['publisher'] or '');year=st.number_input('Anno edizione',0,2100,int(row['year'] or 2026));subject=st.text_input('Soggetto',row['subject'] or '');classification=st.text_input('Classificazione',row['classification'] or '')
                with b:
                    section=st.text_input('Sezione',row['section'] or '');location=st.text_input('Collocazione',row['location'] or '')
                    work_group=st.text_input('Codice opera in più volumi',row['work_group'] or '');volume_label=st.text_input('Numero / descrizione volume',row['volume_label'] or '')
                    register_number=st.text_input('N. registro',row['register_number'] or '');sbn_inventory=st.text_input('Inventario SBN',row['sbn_inventory'] or '')
                    register_source=st.text_input('Registro di provenienza',row['register_source'] or '');copies=st.number_input('Numero copie',1,999,int(row['copies'] or 1));notes=st.text_area('Note',row['notes'] or '')
                if st.form_submit_button('Aggiorna scheda'):
                    section,work_group,book_error=book_fields(location,section,work_group)
                    active=int(fetch('SELECT COUNT(*) n FROM loans WHERE book_id=? AND returned_at IS NULL',(chosen['id'],)).iloc[0,0])
                    if book_error:st.error(book_error)
                    elif not title.strip():st.error('Titolo obbligatorio.')
                    elif copies<active:st.error(f'Impossibile ridurre le copie sotto i {active} prestiti attivi.')
                    elif not location.strip():st.error('Collocazione obbligatoria.')
                    elif conflict('books','location',location,chosen['id']):st.error('Collocazione già presente nel catalogo.')
                    elif inventory_warning(register_number,sbn_inventory,register_source,work_group,chosen['id']):st.error('Identificativo già presente: '+', '.join(inventory_warning(register_number,sbn_inventory,register_source,work_group,chosen['id'])))
                    else:
                        with connect() as c:
                            c.execute('SELECT id FROM books WHERE id=? FOR UPDATE',(ident,)).fetchone()
                            active_locked=c.execute('SELECT COUNT(*) FROM loans WHERE book_id=? AND returned_at IS NULL',(ident,)).fetchone()[0]
                            if copies<active_locked:
                                st.error('Numero copie incompatibile con i prestiti attivi.');return
                            c.execute('''UPDATE books SET title=?,author=?,isbn=?,publisher=?,year=?,subject=?,classification=?,section=?,location=?,register_number=?,sbn_inventory=?,register_source=?,copies=?,notes=?,work_group=?,volume_label=? WHERE id=?''',
                                (title,author,isbn,publisher,year,subject,classification,section,location.strip().upper(),register_number,sbn_inventory,register_source,copies,notes,work_group,volume_label,chosen['id']))
                        notify_success('Scheda bibliografica aggiornata correttamente.')
        if table=='readers':
            with st.form('edit_reader'):
                last=st.text_input('Cognome',r['last_name'] or '');first=st.text_input('Nome',r['first_name'] or '')
                oldkind=r['reader_type'] or ''
                if oldkind not in types: st.warning('Tipologia precedente: '+(oldkind or 'non specificata')+'. Seleziona esplicitamente la nuova categoria.')
                kind=st.selectbox('Tipologia utente',types,index=types.index(oldkind) if oldkind in types else None,placeholder='Seleziona la tipologia')
                course=st.text_input('Corso',r['course'] or '');office=st.text_input('Ufficio',r['office'] or '')
                phone=st.text_input('Telefono',r['phone'] or '');email=st.text_input('Email',r['email'] or '');other=st.text_input('Altri recapiti',r['other_contacts'] or '');notes=st.text_area('Note',r['notes'] or '');reminders=st.checkbox('Consenti promemoria email (non attivi)',bool(r['reminders_enabled']))
                if st.form_submit_button('Aggiorna utente'):
                    if not first.strip() or not last.strip():st.error('Nome e cognome obbligatori.')
                    elif kind is None:st.error('Seleziona la tipologia utente.')
                    else:
                        execute('''UPDATE readers SET name=?,first_name=?,last_name=?,reader_type=?,course=?,office=?,phone=?,email=?,other_contacts=?,notes=?,reminders_enabled=? WHERE id=?''',(first.strip()+' '+last.strip(),first.strip(),last.strip(),kind,course,office,phone,email,other,notes,int(reminders),chosen['id']))
                        notify_success('Dati dell’utente aggiornati correttamente.')
        if table=='journals':
            with st.form('edit_journal_v02'):
                fields={}
                for col,label in [('journal_code','ID periodico'),('title','Titolo'),('subtitle','Sottotitolo'),('publisher','Editore'),('place','Luogo'),('start_year','Anno inizio'),('end_year','Anno fine'),('issn','ISSN / ISBN'),('location','Collocazione'),('notes','Note')]:
                    fields[col]=st.text_input(label,str(r[col]) if r[col] is not None else '')
                if st.form_submit_button('Aggiorna testata'):
                    if not fields['title'].strip():st.error('Titolo obbligatorio.')
                    elif not fields['journal_code'].strip():st.error('Codice periodico obbligatorio.')
                    elif conflict('journals','journal_code',fields['journal_code'],chosen['id']):st.error('Codice periodico già presente.')
                    else:
                        execute('UPDATE journals SET '+','.join(f'{col}=?' for col in fields)+' WHERE id=?',tuple(fields.values())+(chosen['id'],));notify_success('Testata del periodico aggiornata correttamente.')
        if table=='issues':
            with st.form('edit_issue_v022'):
                issue_code=st.text_input('Progressivo inventariale',r['issue_code'] or '');location=st.text_input('Collocazione',r['location'] or '')
                year=st.number_input('Anno',1800,2100,int(r['year'] or 2026));volume=st.text_input('Volume',r['volume'] or '');number=st.text_input('Numero pubblicato (anche 5-6)',r['number'] or '');issue_date=st.text_input('Data',r['issue_date'] or '');pages=st.text_input('Pagine',r['pages'] or '')
                cons=['Non valutato','Ottimo','Buono','Discreto','Deteriorato','Da restaurare'];av=['Disponibile','Non consultabile','Mancante']
                conservation=st.selectbox('Conservazione',cons,index=cons.index(r['conservation']) if r['conservation'] in cons else 0);availability=st.selectbox('Disponibilità',av,index=av.index(r['availability']) if r['availability'] in av else 0);loanable=st.checkbox('Prestabile',value=r['loanable']);conservation_notes=st.text_area('Note conservazione',r['conservation_notes'] or '');notes=st.text_area('Note',r['notes'] or '')
                if st.form_submit_button('Aggiorna fascicolo'):
                    err=issue_duplicate(r['journal_id'],issue_code,location,selected['id'])
                    if not issue_code.strip() or not location.strip():st.error('Progressivo e collocazione obbligatori.')
                    elif err:st.error(err)
                    else:
                        with connect() as c:
                            c.execute('SELECT id FROM issues WHERE id=? FOR UPDATE',(ident,)).fetchone()
                            active_locked=c.execute('SELECT COUNT(*) FROM loans WHERE issue_id=? AND returned_at IS NULL',(ident,)).fetchone()[0]
                            if active_locked and (not loanable or availability!='Disponibile'):
                                st.error('Restituisci il fascicolo prima di modificarne la prestabilità o disponibilità.');return
                            c.execute('''UPDATE issues SET issue_code=?,year=?,volume=?,number=?,issue_date=?,pages=?,location=?,conservation=?,availability=?,conservation_notes=?,notes=?,loanable=? WHERE id=?''',(issue_code,year,volume,number,issue_date,pages,location.strip().upper(),conservation,availability,conservation_notes,notes,loanable,selected['id']))
                        notify_success('Fascicolo aggiornato correttamente.')
        if table=='articles':
            with st.form('edit_article_v022'):
                code=st.text_input('Progressivo articolo',r['article_code'] or '');author=st.text_input('Autori',r['author'] or '');title=st.text_input('Titolo',r['title']);pages=st.text_input('Pagine',r['pages'] or '');keywords=st.text_input('Parole chiave',r['keywords'] or '');dewey=st.text_input('Dewey',r['dewey'] or '');notes=st.text_area('Note',r['notes'] or '')
                if st.form_submit_button('Aggiorna articolo'):
                    if not title.strip() or not code.strip():st.error('Titolo e progressivo obbligatori.')
                    elif article_duplicate(r['issue_id'],code,selected['id']):st.error('Progressivo articolo già presente in questo fascicolo.')
                    else:
                        execute('UPDATE articles SET article_code=?,author=?,title=?,pages=?,keywords=?,dewey=?,notes=? WHERE id=?',(code,author,title,pages,keywords,dewey,notes,selected['id']));notify_success('Articolo aggiornato correttamente.')
        return
    if mode=='Elimina scheda':
        links={'books':[],'readers':[('loans','reader_id')],'journals':[('issues','journal_id')],'issues':[('articles','issue_id'),('loans','issue_id')],'articles':[]}
        deletion_ui(table,ident,str(r.get('title') or r.get('name') or r.get('location')),f'd45_{table}_{ident}',linked=links[table],soft=table=='books'); return
    if mode=='Aggiungi fascicolo':
        j=r
        suggested=next_progressive('issues','issue_code','journal_id',j['id'])
        prefix=(j['journal_code'] or '').strip()
        proposed=f'{prefix}-{suggested}' if prefix else ''
        with st.expander('➕ Nuovo fascicolo'):
            st.caption(f'Progressivo proposto: {suggested} · Collocazione proposta: {proposed or "assegnare prima il codice alla testata"}')
            with st.form('issue_v022'):
                issue_code=st.text_input('Progressivo inventariale (modificabile)',value=suggested);location=st.text_input('Collocazione (lascia vuoto per generarla automaticamente)',value='')
                year=st.number_input('Anno',1800,2100,2026);volume=st.text_input('Volume');number=st.text_input('Numero pubblicato (anche 5-6)');issue_date=st.text_input('Data (come riportata nel fascicolo)');pages=st.text_input('Pagine')
                conservation=st.selectbox('Stato di conservazione',['Non valutato','Ottimo','Buono','Discreto','Deteriorato','Da restaurare']);availability=st.selectbox('Disponibilità',['Disponibile','Non consultabile','Mancante']);loanable=st.checkbox('Prestabile',value=True);conservation_notes=st.text_area('Note sulla conservazione');notes=st.text_area('Note generali')
                if st.form_submit_button('Salva fascicolo'):
                    final_location=location.strip() or (f'{prefix}-{issue_code.strip()}' if prefix else '')
                    err=issue_duplicate(j['id'],issue_code,final_location)
                    if not prefix:st.error('Assegna prima un codice alla testata.')
                    elif not issue_code.strip() or not final_location:st.error('Progressivo e collocazione obbligatori.')
                    elif err:st.error(err)
                    else:
                        execute('''INSERT INTO issues(journal_id,issue_code,year,volume,number,issue_date,pages,location,conservation,availability,conservation_notes,notes,loanable) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)''',(j['id'],issue_code.strip(),year,volume,number,issue_date,pages,final_location,conservation,availability,conservation_notes,notes,loanable));notify_success('Fascicolo salvato correttamente.')
        return
    if mode=='Aggiungi articolo':
        issue=r
        suggested=next_progressive('articles','article_code','issue_id',issue['id'])
        st.caption(f"Codice proposto: {(issue['location'] or 'FASCICOLO')}-{suggested}")
        with st.expander('➕ Nuovo articolo'):
            with st.form('article_v022',clear_on_submit=True):
                article_code=st.text_input('Progressivo articolo (modificabile)',value=suggested);author=st.text_input('Autori');title=st.text_input('Titolo articolo *');pages=st.text_input('Pagine');keywords=st.text_input('Parole chiave');dewey=st.text_input('Classificazione Dewey');notes=st.text_area('Note')
                if st.form_submit_button('Salva articolo'):
                    if not title.strip() or not article_code.strip():st.error('Titolo e progressivo obbligatori.')
                    elif article_duplicate(issue['id'],article_code):st.error('Progressivo articolo già presente in questo fascicolo.')
                    else:
                        execute('''INSERT INTO articles(issue_id,article_code,author,title,pages,keywords,dewey,notes) VALUES(?,?,?,?,?,?,?,?)''',(issue['id'],article_code.strip(),author,title,pages,keywords,dewey,notes));notify_success('Articolo registrato correttamente nello spoglio.')
        return
    detail={k:display_value(k,v) for k,v in r.items() if k not in HIDDEN_FIELDS and not (table=='readers' and k=='name')}
    # Group fields across two columns; no internal identifiers or obsolete rank.
    detail={k:v for k,v in detail.items() if v!=''}
    cols=st.columns(2)
    for n,(k,v) in enumerate(detail.items()):
        with cols[n%2]:
            st.caption(FIELD_LABELS.get(k,k.replace('_',' ').capitalize()))
            st.write(str(v))
    if table in ('books','issues','readers'):
        field={'books':'book_id','issues':'issue_id','readers':'reader_id'}[table]
        history=options(f"""SELECT l.id,l.loan_date,l.due_date,l.returned_at,l.renewals,l.issue_id,r.name,COALESCE(b.title,j.title) AS title FROM loans l JOIN readers r ON r.id=l.reader_id LEFT JOIN books b ON b.id=l.book_id LEFT JOIN issues i ON i.id=l.issue_id LEFT JOIN journals j ON j.id=i.journal_id WHERE l.{field}=? ORDER BY l.loan_date DESC""",(ident,))
        active=[l for l in history if not l['returned_at']]
        if table!='readers':
            available=(max(0,r['copies']-len(active)) if not r['withdrawn'] else 0) if table=='books' else int(r['loanable'] and r['availability']=='Disponibile' and not active)
            st.write(f'Copie prestabili disponibili: {available}')
            if available:
                with st.expander('Prendi in prestito'): loan_form45(table,ident)
        for l in active:
            st.write(f"Prestito attivo: {l['name']} · {l['title']} · scadenza {display_date(l['due_date'])}")
            a,b=st.columns(2)
            if a.button('Restituisci',key=f'dret{l["id"]}'):
                execute('UPDATE loans SET returned_at=? WHERE id=? AND returned_at IS NULL',(date.today().isoformat(),l['id']));notify_success('Restituzione registrata.')
            if b.button('Rinnova di '+str(7 if l['issue_id'] is not None else 30)+' giorni',key=f'dren{l["id"]}'):
                msg=renew45(l['id'])
                if msg: notify_success(msg)
                else: st.warning('Prestito non più attivo.')
        st.subheader('Storico prestiti'); st.dataframe(display_frame(history).rename(columns={'Nominativo':'Utente'}),hide_index=True,use_container_width=True)
    if table=='journals':
        st.subheader('Fascicoli collegati')
        record_rows('issues',options('SELECT id,location,year,number FROM issues WHERE journal_id=? ORDER BY location',(ident,)),f'related_issues_{ident}')
    if table=='issues':
        st.subheader('Testata di appartenenza')
        record_rows('journals',options('SELECT id,journal_code,title FROM journals WHERE id=?',(r['journal_id'],)),f'related_journal_{ident}')
        st.subheader('Articoli collegati')
        record_rows('articles',options('SELECT id,article_code,title,author FROM articles WHERE issue_id=? ORDER BY article_code',(ident,)),f'related_articles_{ident}')
    if table=='articles':
        st.subheader('Fascicolo di appartenenza')
        record_rows('issues',options('SELECT id,location,year,number FROM issues WHERE id=?',(r['issue_id'],)),f'related_issue_{ident}')
        st.subheader('Testata di appartenenza')
        record_rows('journals',options('SELECT j.id,j.journal_code,j.title FROM journals j JOIN issues i ON i.journal_id=j.id WHERE i.id=?',(r['issue_id'],)),f'related_journal_article_{ident}')


st.title('📚 Biblioteca ISMA')
st.caption('Versione 0.4.6 • COLLAUDO • Database Supabase condiviso • Solo dati fittizi')
st.warning('Versione di collaudo: autenticazione e database condiviso attivi, ma sicurezza, backup e concorrenza ancora da validare. Non inserire dati reali o riservati.',icon='⚠️')
# A full rerun outside a dialog invalidates any stale dialog context.
st.session_state['in_record46']=False
page=st.sidebar.radio('Navigazione',['🏠 Panoramica','📚 Catalogo monografie','📰 Catalogo periodici','🔄 Prestiti','👥 Utenti','🏷️ Etichette','📥 Anteprima inventari','📤 Esporta Excel','⚙️ Informazioni'])
if st.session_state.get('isma_success_message'):
    st.success(st.session_state.pop('isma_success_message'), icon='✅')

def _excel_text(v):
    if v is None:
        return ''
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()

REVIEW_FIELDS=('Collocazione','N. registro','Inventario SBN','Titolo','Autore','Editore','Anno','ISBN','Copie','Note')

def valid_correction(values):
    out={}
    for key in REVIEW_FIELDS:
        if key not in values: continue
        value=values[key]
        if key=='Anno':
            if value is not None and (type(value) is not int or not 1500<=value<=2100): raise ValueError('Anno non valido')
        elif key=='Copie':
            if type(value) is not int or not 1<=value<=9999: raise ValueError('Copie non valide')
        elif not isinstance(value,str): raise ValueError('Campo testuale non valido')
        out[key]=value
    if 'Collocazione' in out:
        out['Collocazione']=out['Collocazione'].strip().upper()
        if not re.fullmatch(r'[A-Z]+-\d+(?:-\d+)*',out['Collocazione']): raise ValueError('Collocazione non valida')
    if 'Titolo' in out and not out['Titolo'].strip(): raise ValueError('Titolo obbligatorio')
    return out

def _register_rows(file_obj):
    """Anteprima di TUTTI i fogli; nessuna scrittura al database."""
    from openpyxl import load_workbook
    from collections import defaultdict
    wb = load_workbook(file_obj, read_only=True, data_only=True)
    records, used, issues = [], [], []
    try:
        for sheet in wb:
            name = sheet.title.strip()
            if 'SCARICO' in name.upper():
                issues.append(f'{name}: escluso dall’anteprima perché registro di scarico; verificare la classificazione')
                continue
            sheet.reset_dimensions()
            iterator = sheet.iter_rows(values_only=True)
            header = next(iterator, ())
            cells = [re.sub(r'\s+', ' ', _excel_text(x).upper()).strip() for x in header]
            def find(*fragments):
                return next((i for i, x in enumerate(cells) if any(f in x for f in fragments)), None)
            idx_reg = find('REGISTRO INVENTARIO')
            idx_sbn = find('INVENTARIO SBN')
            idx_author = find('AUTORE')
            idx_title = find('TITOLO')
            idx_qty = find('Q.TA', 'Q.TÀ')
            idx_pub = find('EDITORE')
            idx_year = find('ANNO ED')
            idx_loc = find('COLLOCAZ')
            idx_pages = find('PAGINE')
            idx_price = find('PREZZO')
            idx_isbn = find('ISBN')
            idx_notes = find('NOTE', 'N0TE')
            if idx_title is None or idx_loc is None or idx_reg is None:
                issues.append(f'{name}: intestazioni da verificare; foglio non importabile finché non corretto')
                continue
            used.append(name)
            def val(row, i):
                return _excel_text(row[i]) if i is not None and i < len(row) else ''
            for line, row in enumerate(iterator, 2):
                title = val(row, idx_title)
                if not title:
                    if any(val(row, idx) for idx in (idx_reg,idx_sbn,idx_author,idx_loc)):
                        issues.append(f'{name}, riga {line}: dati presenti senza titolo; riga da verificare')
                    continue
                letter = val(row, idx_loc).upper()
                number = val(row, idx_loc + 1)
                # Non alterare i suffissi storici (es. 947-1).
                if re.fullmatch(r'\d+', number):
                    number = number.zfill(3)
                location = f'{letter}-{number}' if letter and number else ''
                warnings = []
                if not location:
                    warnings.append('Collocazione incompleta')
                elif not re.fullmatch(r'[A-Z]+-\d+(?:-\d+)*', location):
                    warnings.append('Formato collocazione da verificare')
                year_raw = val(row, idx_year)
                year = int(year_raw) if re.fullmatch(r'\d{4}', year_raw) and 1500 <= int(year_raw) <= 2100 else None
                if year_raw and year is None:
                    warnings.append('Anno non riconosciuto')
                quantity = val(row, idx_qty)
                copies = int(quantity) if re.fullmatch(r'\d+', quantity) and int(quantity) > 0 else 1
                if quantity and str(copies) != quantity:
                    warnings.append('Quantità da verificare')
                details = '; '.join(filter(None, [
                    f'Pagine: {val(row, idx_pages)}' if val(row, idx_pages) else '',
                    f'Prezzo storico: {val(row, idx_price)}' if val(row, idx_price) else '',
                    val(row, idx_notes)]))
                records.append({'Foglio': name, 'Riga': line, 'Collocazione': location,
                    'Titolo': title, 'Autore': val(row, idx_author), 'Editore': val(row, idx_pub),
                    'Anno': year, 'ISBN': val(row, idx_isbn), 'N. registro': val(row, idx_reg),
                    'Inventario SBN': val(row, idx_sbn), 'Copie': copies, 'Note': details,
                    'Anomalie': '; '.join(warnings)})
    finally:
        wb.close()
    by_location = defaultdict(list)
    for rec in records:
        if rec['Collocazione']:
            by_location[rec['Collocazione'].casefold()].append(rec)
    conflicts = []
    for loc, group in by_location.items():
        if len(group) < 2:
            continue
        inventories = {(r['N. registro'].strip().casefold(), r['Inventario SBN'].strip().casefold()) for r in group}
        kind = 'Collocazione condivisa: inventari diversi, conferma richiesta' if len(inventories) > 1 else 'Possibile duplicazione: stessi inventari'
        for rec in group:
            rec['Anomalie'] = '; '.join(filter(None, [rec['Anomalie'], kind]))
        conflicts.append({'Collocazione': group[0]['Collocazione'], 'Tipo': kind,
            'Riferimenti': ', '.join(f"{r['Foglio']} riga {r['Riga']} (registro {r['N. registro']}; SBN {r['Inventario SBN']})" for r in group)})
    return records, used, issues, conflicts

if page=='🏠 Panoramica':
    books=fetch('SELECT COUNT(*) n FROM books').iloc[0,0]
    active=fetch('SELECT COUNT(*) n FROM loans WHERE returned_at IS NULL').iloc[0,0]
    late=fetch('SELECT COUNT(*) n FROM loans WHERE returned_at IS NULL AND due_date < ?', (date.today().isoformat(),)).iloc[0,0]
    readers=fetch('SELECT COUNT(*) n FROM readers').iloc[0,0]
    a,b,c,d=st.columns(4)
    a.metric('Volumi',books); b.metric('Prestiti attivi',active); c.metric('Scaduti',late); d.metric('Utenti',readers)
    st.subheader('Prestiti in corso')
    st.dataframe(display_frame(fetch('''SELECT l.id AS id,COALESCE(b.title,j.title || ' / ' || COALESCE(i.issue_code,i.id::text)) AS Titolo,r.name AS Utente,l.loan_date AS Inizio,l.due_date AS Scadenza FROM loans l LEFT JOIN books b ON b.id=l.book_id LEFT JOIN issues i ON i.id=l.issue_id LEFT JOIN journals j ON j.id=i.journal_id JOIN readers r ON r.id=l.reader_id WHERE l.returned_at IS NULL ORDER BY l.due_date''')),hide_index=True,use_container_width=True)

elif page=='📚 Catalogo monografie':
    st.header('Catalogo bibliografico e inventariale')
    st.caption('Collocazione, numero del registro e inventario SBN sono campi distinti. Le copie condividono eventualmente il numero di registro.')
    term=st.text_input('Cerca per titolo, autore, ISBN, soggetto, collocazione, registro o inventario SBN', key='book_search')
    st.caption('Per velocizzare il catalogo vengono mostrate al massimo 50 schede alla volta. Digita almeno 2 caratteri per cercare.')
    cols=['title','author','isbn','subject','location','register_number','sbn_inventory','section','register_source','work_group','volume_label','classification']
    advanced={}
    with st.expander('Ricerca avanzata'):
        left,right=st.columns(2)
        for n,(col,label) in enumerate([('title','Titolo'),('author','Autore'),('location','Collocazione'),('register_number','N. registro'),('sbn_inventory','Inventario SBN'),('isbn','ISBN'),('publisher','Editore'),('classification','Dewey')]):
            v=(left if n%2==0 else right).text_input(label,key='adv46_'+col).strip()
            if v: advanced[col]=v
        availability_filter=st.selectbox('Disponibilità',['Tutte','Disponibile','In prestito','Dismesso'],key='adv46_avail')
    if len(term.strip()) >= 2 or advanced or availability_filter!='Tutte':
        conditions=[]; params=[]
        if len(term.strip())>=2:
            conditions.append('('+' OR '.join(f"COALESCE({col}, '') ILIKE ?" for col in cols)+')')
            params.extend(['%'+term.strip()+'%']*len(cols))
        for col,val in advanced.items():
            conditions.append(f"COALESCE({col}, '') ILIKE ?");params.append('%'+val+'%')
        active_sql='(SELECT COUNT(*) FROM loans l WHERE l.book_id=books.id AND l.returned_at IS NULL)'
        filters={'Disponibile':f'withdrawn=0 AND copies>{active_sql}','In prestito':f'withdrawn=0 AND {active_sql}>0','Dismesso':'withdrawn<>0'}
        if availability_filter in filters: conditions.append(filters[availability_filter])
        where=' AND '.join('('+c+')' for c in conditions) or 'TRUE'
        params=tuple(params)
        q=f'''SELECT id, title AS Titolo, author AS Autore, isbn AS ISBN, location AS Collocazione,
                register_number AS "N. registro", sbn_inventory AS "Inventario SBN", copies AS Copie,
                CASE WHEN withdrawn<>0 THEN 0 ELSE GREATEST(0,copies-(SELECT COUNT(*) FROM loans l WHERE l.book_id=books.id AND l.returned_at IS NULL)) END AS Disponibili,
                CASE WHEN withdrawn<>0 THEN 'Dismesso' WHEN copies>(SELECT COUNT(*) FROM loans l WHERE l.book_id=books.id AND l.returned_at IS NULL) THEN 'Disponibile' ELSE 'In prestito' END AS Stato FROM books WHERE ({where}) ORDER BY title LIMIT 50'''
        results=fetch(q,params)
        record_rows("books",results.to_dict("records"),"book45")
        if len(results)==50:st.info('Visualizzati i primi 50 risultati: affina la ricerca per individuare la scheda.')
    elif term.strip():
        st.info('Inserisci almeno due caratteri.')
    else:
        st.info('Inserisci un termine per cercare nel catalogo. Nessun caricamento completo automatico.')
    with st.expander('➕ Nuova scheda bibliografica / inventariale'):
        isbn_lookup=st.text_input('ISBN da cercare',key='isbn_lookup_v040',help='Inserisci ISBN-10 o ISBN-13 e premi il pulsante.')
        if st.button('🔎 Cerca dati bibliografici',key='lookup_isbn_v040'):
            try:
                found=lookup_isbn(isbn_lookup)
                if found:
                    st.session_state['isbn_prefill_v040']=found
                    st.success('Dati trovati. Verificali e completa i campi prima di salvare.')
                else:
                    st.session_state.pop('isbn_prefill_v040', None)
                    st.warning('Nessun dato trovato. Puoi compilare la scheda manualmente.')
            except (requests.RequestException, ValueError) as exc:
                st.error('Ricerca ISBN non riuscita: verifica il codice o riprova. Puoi inserire i dati manualmente.')
        prefill=st.session_state.get('isbn_prefill_v040',{})
        with st.form('add_book_v02',clear_on_submit=True):
            a,b=st.columns(2)
            with a:
                title=st.text_input('Titolo *',value=prefill.get('title',''));author=st.text_input('Autore',value=prefill.get('author',''));isbn=st.text_input('ISBN',value=prefill.get('isbn',''));publisher=st.text_input('Editore',value=prefill.get('publisher',''));year=st.number_input('Anno edizione',0,2100,int(prefill.get('year') or 2026))
                subject=st.text_input('Soggetto');classification=st.text_input('Classificazione Decimale Dewey (CDD)')
            with b:
                section=st.text_input('Sezione disciplinare (es. K)');location=st.text_input('Collocazione (es. G-120 oppure G-120-001)')
                work_group=st.text_input('Codice opera in più volumi (es. G-120)');volume_label=st.text_input('Numero / descrizione volume (es. 001)')
                register_number=st.text_input('N. registro inventario');sbn_inventory=st.text_input('Inventario SBN')
                register_source=st.text_input('Registro di provenienza');copies=st.number_input('Numero copie',1,999,1)
                notes=st.text_area('Note inventariali')
            if st.form_submit_button('Salva scheda'):
                section,work_group,book_error=book_fields(location,section,work_group)
                if book_error:st.error(book_error)
                elif not title.strip():st.error('Il titolo è obbligatorio.')
                elif not location.strip():st.error('La collocazione è obbligatoria.')
                elif conflict('books','location',location):st.error('Collocazione già presente nel catalogo.')
                elif inventory_warning(register_number,sbn_inventory,register_source,work_group):st.error('Identificativo già presente: '+', '.join(inventory_warning(register_number,sbn_inventory,register_source,work_group))+'. Per volumi della stessa opera, indicare lo stesso codice opera in più volumi.')
                else:
                    execute('''INSERT INTO books(title,author,isbn,publisher,year,subject,classification,section,location,register_number,sbn_inventory,register_source,copies,notes,work_group,volume_label)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',(title,author,isbn,publisher,year,subject,classification,section,location.strip().upper(),register_number,sbn_inventory,register_source,copies,notes,work_group,volume_label))
                    st.session_state.pop('isbn_prefill_v040',None)
                    notify_success('Scheda bibliografica salvata correttamente.')
    with st.expander('📖 Consulta Dewey (orientamento per classi principali)'):
        st.caption('Ricerca per numero o argomento sulle 10 classi principali. Non è una consultazione completa delle tavole Dewey: per la classificazione dettagliata occorre una fonte autorizzata.')
        dewey_classes=[('000','Generalità, informatica e informazione'),('100','Filosofia e psicologia'),('200','Religione'),('300','Scienze sociali'),('400','Linguaggio'),('500','Scienze naturali e matematica'),('600','Tecnologia e scienze applicate'),('700','Arti e attività ricreative'),('800','Letteratura'),('900','Storia e geografia')]
        dw=st.text_input('Cerca un codice o un argomento',key='dewey_term_v040')
        matches=[(n,d) for n,d in dewey_classes if dw.strip().casefold() in n.casefold() or dw.strip().casefold() in d.casefold()] if dw.strip() else dewey_classes
        st.dataframe(pd.DataFrame(matches,columns=['Classe','Descrizione']),hide_index=True,use_container_width=True)
        st.caption('Le classi mostrate sono generali: non scegliere un codice dettagliato basandoti solo su questa tabella.')
    st.info('Importazione Excel e riconciliazione Access/SBN: da sviluppare con anteprima e controlli prima di qualsiasi scrittura nel database.')

elif page=='👥 Utenti':
    st.header('Utenti')
    types=['Quadro Permanente','Frequentatori ISMA','Quadro Permanente Douhet','Studenti Douhet','Docenti Douhet','Altro']
    with st.expander('➕ Nuovo utente'):
        with st.form('new_reader',clear_on_submit=True):
            last=st.text_input('Cognome *');first=st.text_input('Nome *');kind=st.selectbox('Tipologia utente',types);course=st.text_input('Corso');office=st.text_input('Ufficio')
            phone=st.text_input('Telefono');email=st.text_input('Email');other=st.text_input('Altri recapiti');notes=st.text_area('Note');reminders=st.checkbox('Consenti promemoria email (non attivi nella demo)')
            if st.form_submit_button('Salva utente'):
                if first.strip() and last.strip():
                    execute('''INSERT INTO readers(name,first_name,last_name,reader_type,course,office,phone,email,other_contacts,notes,reminders_enabled) VALUES(?,?,?,?,?,?,?,?,?,?,?)''',(first.strip()+' '+last.strip(),first.strip(),last.strip(),kind,course,office,phone,email,other,notes,int(reminders)))
                    notify_success('Nuovo utente registrato correttamente.')
                else:st.error('Nome e cognome sono obbligatori.')
    reader_term=st.text_input('Cerca utente da modificare per nome, cognome o corso',key='reader_search_v040',on_change=lambda:st.session_state.update(user_page46=1))
    user_page=st.number_input('Pagina utenti',min_value=1,value=1,step=1,key='user_page46')
    user_like='%'+reader_term.strip()+'%'
    people=options("SELECT id,last_name AS \"Cognome\",first_name AS \"Nome\",reader_type AS \"Tipologia utente\",course AS \"Corso\",office AS \"Ufficio\" FROM readers WHERE COALESCE(first_name,'') ILIKE ? OR COALESCE(last_name,'') ILIKE ? OR COALESCE(course,'') ILIKE ? OR COALESCE(name,'') ILIKE ? ORDER BY last_name,first_name,id LIMIT 50 OFFSET ?",(user_like,user_like,user_like,user_like,(int(user_page)-1)*50))
    record_rows('readers',people,'reader45')
    if not people: st.info('Nessun utente in questa pagina.')

elif page=='🔄 Prestiti':
    st.header('Prestiti e restituzioni')
    tab1,tab2,tab3=st.tabs(['Nuovo prestito','Prestiti attivi','Storico completo'])
    with tab1:
        kind=st.selectbox('Tipologia risorsa',['Monografia','Fascicolo'],key='loan_kind46')
        loan_book_search=st.text_input('Cerca fascicolo per testata, collocazione, anno o numero' if kind=='Fascicolo' else 'Cerca volume per titolo, collocazione o ISBN',key='loan_book_search_v040')
        loan_reader_search=st.text_input('Cerca utente per cognome o nome',key='loan_reader_search_v040')
        like='%'+loan_book_search.strip()+'%'; userlike='%'+loan_reader_search.strip()+'%'
        available=[]; people=[]
        if len(loan_book_search.strip())>=2:
            if kind=='Fascicolo':
                available=options("SELECT i.id,j.title,i.location AS inventory FROM issues i JOIN journals j ON j.id=i.journal_id WHERE i.loanable AND i.availability='Disponibile' AND NOT EXISTS (SELECT 1 FROM loans l WHERE l.issue_id=i.id AND l.returned_at IS NULL) AND (j.title ILIKE ? OR i.location ILIKE ? OR i.year::text ILIKE ? OR i.number ILIKE ?) LIMIT 50",(like,)*4)
            else:
                available=options('SELECT id,title,location AS inventory FROM books WHERE withdrawn=0 AND copies>(SELECT COUNT(*) FROM loans l WHERE l.book_id=books.id AND l.returned_at IS NULL) AND (title ILIKE ? OR location ILIKE ? OR isbn ILIKE ?) LIMIT 50',(like,)*3)
        if len(loan_reader_search.strip())>=2: people=options('SELECT id,name FROM readers WHERE name ILIKE ? OR last_name ILIKE ? LIMIT 50',(userlike,)*2)
        book=st.selectbox('Risorsa',available,format_func=lambda x:f'{x["title"]} — {x["inventory"]}') if available else None
        if not available: st.info('Nessuna risorsa prestabile trovata.' if len(loan_book_search.strip())>=2 else 'Cerca una risorsa (almeno 2 caratteri).')
        person=st.selectbox('Utente',people,format_func=lambda x:x['name']) if people else None
        if not people: st.info('Nessun utente trovato.' if len(loan_reader_search.strip())>=2 else 'Cerca un utente (almeno 2 caratteri).')
        if book and person:
            start=st.date_input('Data prestito',date.today()); st.write('Scadenza: '+(start+timedelta(days=7 if kind=='Fascicolo' else 30)).strftime('%d/%m/%Y'))
            if st.button('Registra prestito'):
                try:
                    if register_loan('issues' if kind=='Fascicolo' else 'books',book['id'],person['id'],start): notify_success('Prestito registrato correttamente.')
                    else: st.error('Risorsa non disponibile.')
                except psycopg.errors.IntegrityError: st.error('Prestito non registrato: verifica risorsa e utente.')
    with tab2:
        active_search=st.text_input('Filtra prestiti attivi per titolo, collocazione o utente',key='active_loan_search_v040')
        active_like='%'+active_search.strip()+'%'
        current=options('''SELECT l.id,COALESCE(b.title,j.title || ' / ' || COALESCE(i.issue_code,i.id::text)) AS title,r.name,l.due_date,l.loan_date,COALESCE(b.location,i.location) AS location,l.issue_id FROM loans l LEFT JOIN books b ON b.id=l.book_id LEFT JOIN issues i ON i.id=l.issue_id LEFT JOIN journals j ON j.id=i.journal_id JOIN readers r ON r.id=l.reader_id WHERE l.returned_at IS NULL AND (COALESCE(b.title,j.title) ILIKE ? OR COALESCE(b.location,i.location) ILIKE ? OR r.name ILIKE ?) ORDER BY l.due_date LIMIT 100''',(active_like,active_like,active_like))
        if not current:st.info('Nessun prestito attivo corrispondente.')
        else:
            for loan in current:
                with st.container(border=True):
                    st.write(f'**{loan["title"]}** — {loan["name"]} · scadenza {display_date(loan["due_date"])}')
                    a,b=st.columns(2)
                    if a.button('Registra restituzione',key=f'return_{loan["id"]}'):
                        with connect() as c:
                            changed=c.execute('UPDATE loans SET returned_at=? WHERE id=? AND returned_at IS NULL',(date.today().isoformat(),loan['id'])).rowcount
                            # La disponibilità è calcolata dai prestiti attivi, senza cancellare lo storico.
                        if changed:
                            notify_success('Restituzione registrata correttamente. Il volume è nuovamente disponibile.')
                        else:
                            st.warning('Il prestito risulta già restituito: nessuna modifica effettuata.')
                    with st.expander('Modifica scadenza'):
                        try:
                            existing_due=date.fromisoformat(str(loan['due_date'])[:10])
                        except ValueError:
                            existing_due=date.today()+timedelta(days=30)
                        new_due=st.date_input('Nuova scadenza',value=existing_due,key=f'due_{loan["id"]}')
                        if st.button('Salva nuova scadenza',key=f'save_due_{loan["id"]}'):
                            if new_due < date.fromisoformat(str(loan['loan_date'])[:10]):
                                st.error('La scadenza non può precedere la data del prestito.')
                            else:
                                execute('UPDATE loans SET due_date=? WHERE id=? AND returned_at IS NULL',(new_due.isoformat(),loan['id']))
                                notify_success('Scadenza del prestito aggiornata correttamente.')
                    days=7 if loan['issue_id'] is not None else 30
                    if b.button(f'Rinnova di {days} giorni',key=f'renew_{loan["id"]}'):
                        msg=renew45(loan['id'])
                        if msg: notify_success(msg)
                        else: st.warning('Prestito già restituito.')
    with tab3:
        st.dataframe(display_frame(fetch('''SELECT l.id,COALESCE(b.title,j.title || ' / ' || COALESCE(i.issue_code,i.id::text)) AS Titolo,r.name AS Utente,l.loan_date AS Prestito,l.due_date AS Scadenza,l.returned_at AS Restituzione,l.renewals AS Rinnovi,CASE WHEN l.returned_at IS NULL THEN 'Attivo' ELSE 'Restituito' END AS Stato FROM loans l LEFT JOIN books b ON b.id=l.book_id LEFT JOIN issues i ON i.id=l.issue_id LEFT JOIN journals j ON j.id=i.journal_id JOIN readers r ON r.id=l.reader_id ORDER BY l.loan_date DESC''')),hide_index=True,use_container_width=True)
        st.caption('I prestiti restituiti rimangono registrati. In questa demo non è prevista la cancellazione dello storico.')

elif page=='📰 Catalogo periodici':
    st.header('Periodici e spoglio')
    term=st.text_input('Cerca testata per titolo o codice',key='tree_search45')
    with st.expander('➕ Nuova testata'):
        codes=options('SELECT journal_code FROM journals')
        numbers=[int(m.group(1)) for row in codes if (m:=re.fullmatch(r'RIV-(\d+)',str(row['journal_code'] or '').upper()))]
        suggested_code=f'RIV-{max(numbers,default=0)+1:03d}'
        with st.form('journal_v02'):
            code=st.text_input('Codice testata',value=suggested_code);title=st.text_input('Titolo *');subtitle=st.text_input('Sottotitolo');publisher=st.text_input('Editore');place=st.text_input('Luogo');start_year=st.text_input('Anno inizio');end_year=st.text_input('Anno fine');issn=st.text_input('ISSN / ISBN');location=st.text_input('Collocazione');notes=st.text_area('Note')
            if st.form_submit_button('Salva testata'):
                if not code.strip():st.error('Codice periodico obbligatorio.')
                elif conflict('journals','journal_code',code):st.error('Codice periodico già presente.')
                elif title.strip():
                    execute('''INSERT INTO journals(journal_code,title,subtitle,publisher,place,start_year,end_year,issn,location,notes) VALUES(?,?,?,?,?,?,?,?,?,?)''',(code,title,subtitle,publisher,place,start_year,end_year,issn,location,notes));notify_success('Testata del periodico salvata correttamente.')
    journals=options('SELECT id,title,journal_code FROM journals WHERE title ILIKE ? OR journal_code ILIKE ? ORDER BY title LIMIT 100',('%'+term+'%','%'+term+'%'))
    for j in journals:
        jid=j['id']; a,b=st.columns([5,1])
        expanded=a.checkbox(f"{j['journal_code']} · {j['title']}",key=f'tree_j{jid}')
        if b.button('Scheda testata',key=f'tree_jb{jid}'): open_record('journals',jid)
        if expanded:
            issues=options("SELECT id,location,year,number,CASE WHEN EXISTS (SELECT 1 FROM loans WHERE issue_id=issues.id AND returned_at IS NULL) THEN 'In prestito' WHEN NOT loanable AND availability='Disponibile' THEN 'Solo consultazione' ELSE availability END AS stato FROM issues WHERE journal_id=? ORDER BY location",(jid,))
            for i in issues:
                iid=i['id']; _,a,b=st.columns([1,5,2])
                opened=a.checkbox(f"{i['location']} · {i['year']} / {i['number']} · {i['stato']}",key=f'tree_i{iid}')
                if b.button('Scheda fascicolo',key=f'tree_ib{iid}'): open_record('issues',iid)
                if opened:
                    for ar in options('SELECT id,title,author FROM articles WHERE issue_id=? ORDER BY article_code',(iid,)):
                        _,a,b=st.columns([2,5,2]); a.write(ar['title'])
                        if b.button('Scheda articolo',key=f'tree_a{ar["id"]}'): open_record('articles',ar['id'])
    st.subheader('Ricerca trasversale')
    q=st.text_input('Titolo, autore, Dewey, testata, collocazione, anno o numero',key='cross45')
    if len(q.strip())>=2:
        like='%'+q.strip()+'%'
        record_rows('issues',options('SELECT i.id,j.title,i.location,i.year,i.number FROM issues i JOIN journals j ON j.id=i.journal_id WHERE j.title ILIKE ? OR i.location ILIKE ? OR i.year::text ILIKE ? OR i.number ILIKE ? LIMIT 100',(like,)*4),'crossi')
        record_rows('articles',options('SELECT a.id,a.title,a.author,i.location,j.title AS testata FROM articles a JOIN issues i ON i.id=a.issue_id JOIN journals j ON j.id=i.journal_id WHERE a.title ILIKE ? OR a.author ILIKE ? OR a.dewey ILIKE ? OR a.keywords ILIKE ? OR j.title ILIKE ? OR i.location ILIKE ? LIMIT 100',(like,)*6),'crossa')

elif page=='📥 Anteprima inventari':
    st.header('Anteprima registri inventariali Excel — collaudo 0.4.6')
    st.info('Ambiente di anteprima: nessuna scrittura nel database. Le correzioni non modificano il file Excel originale.')
    uploaded = st.file_uploader('Carica un registro Excel .xlsx', type=['xlsx'], key='inventory_preview')
    if uploaded:
        try:
            raw = uploaded.getvalue()
            digest = hashlib.sha256(raw).hexdigest()
            entries, used, issues, collisions = _register_rows(io.BytesIO(raw))
            # Le decisioni sono separate per contenuto del file, non solo per nome.
            state_key = 'isma_043_review_' + digest
            if state_key not in st.session_state:
                st.session_state[state_key] = {'decisioni': {}, 'correzioni': {}}
            review = st.session_state[state_key]
            review.setdefault('esclusioni',[])
            rowkeys={f"{r['Foglio']}|{r['Riga']}" for r in entries}
            st.write('**Registri letti:** ' + (', '.join(used) if used else 'nessuno'))
            if issues:
                st.error('Fogli da verificare: ' + '; '.join(issues))
            st.caption(f'Identificativo file (SHA-256): {digest[:16]}… — le decisioni si applicano solo a questo identico file.')

            st.subheader('Riprendi una verifica precedente')
            saved = st.file_uploader('Carica il file JSON di lavoro esportato in precedenza (facoltativo)', type=['json'], key='isma_043_resume')
            if saved and st.button('Ripristina decisioni dal JSON', key='isma_043_restore'):
                try:
                    payload = json.loads(saved.getvalue().decode('utf-8'))
                    if not isinstance(payload,dict) or payload.get('versione') not in ('0.4.3','0.4.6') or payload.get('sha256_excel') != digest:
                        st.error('Il file di lavoro non corrisponde a questo Excel oppure ha una versione non supportata (0.4.3 / 0.4.6).')
                    else:
                        if not isinstance(payload.get('decisioni',{}),dict) or not isinstance(payload.get('correzioni',{}),dict):
                            raise ValueError('Struttura JSON non valida')
                        restored_corrections={str(k):valid_correction(v) for k,v in payload.get('correzioni',{}).items() if k in rowkeys and isinstance(v,dict)}
                        raw_exclusions=payload.get('esclusioni',[])
                        if not isinstance(raw_exclusions,list) or any(not isinstance(k,str) for k in raw_exclusions): raise ValueError('Esclusioni non valide')
                        restored_exclusions=[k for k in raw_exclusions if k in rowkeys]
                        for widget_key in list(st.session_state.keys()):
                            if str(widget_key).startswith(f'isma_043_choice_{digest}_'):
                                del st.session_state[widget_key]
                        review['restore_revision']=int(review.get('restore_revision',0))+1
                        review['decisioni'] = {str(k): v for k, v in payload.get('decisioni', {}).items() if v in ('Conferma', 'Correggi', 'Rinvia')}
                        review['correzioni'] = restored_corrections
                        review['esclusioni'] = restored_exclusions
                        st.success('Decisioni ripristinate. Verifica il riepilogo prima di proseguire.')
                except (ValueError, UnicodeDecodeError, TypeError):
                    st.error('File JSON non leggibile o non valido.')

            by_loc = {}
            for rec in entries:
                if rec['Collocazione']:
                    by_loc.setdefault(rec['Collocazione'].casefold(), []).append(rec)
            st.subheader('Collocazioni ripetute')
            if collisions:
                st.dataframe(pd.DataFrame(collisions), hide_index=True, use_container_width=True)
                st.caption('I numeri SBN vengono confrontati esattamente come presenti nel registro: non viene ipotizzata alcuna equivalenza tra prefissi.')
                for item in collisions:
                    loc = item['Collocazione']
                    group = by_loc.get(loc.casefold(), [])
                    key = loc.casefold()
                    with st.expander(f"⚠️ {loc} — {item['Tipo']}"):
                        displayed=[{**rec, **{k:v for k,v in review['correzioni'].get(f"{rec['Foglio']}|{rec['Riga']}",{}).items() if k in REVIEW_FIELDS}} for rec in group]
                        st.dataframe(pd.DataFrame(displayed)[['Foglio','Riga','Titolo','Autore','Collocazione','N. registro','Inventario SBN','Anomalie']], hide_index=True, use_container_width=True)
                        decision_options = ['Da verificare', 'Conferma', 'Correggi', 'Rinvia']
                        previous = review['decisioni'].get(key, 'Da verificare')
                        choice = st.selectbox('Esito della verifica', decision_options, index=decision_options.index(previous) if previous in decision_options else 0, key=f'isma_043_choice_{digest}_{key}')
                        review['decisioni'][key] = choice
                        if choice == 'Conferma':
                            st.caption('Conferma consapevole: le registrazioni rimangono distinte e condividono la collocazione.')
                        elif choice == 'Rinvia':
                            st.caption('Verifica sospesa: queste schede non sono validate.')
                        elif choice == 'Correggi':
                            st.caption('Correggi uno o più valori qui sotto. Le modifiche valgono soltanto per questa anteprima.')
                            for rec in group:
                                rowkey = f"{rec['Foglio']}|{rec['Riga']}"
                                existing = review['correzioni'].get(rowkey, {})
                                st.markdown(f"**{rec['Foglio']} — riga {rec['Riga']}**")
                                with st.form(key=f'isma_043_edit_{digest}_{rowkey}_{review.get("restore_revision",0)}'):
                                    new_loc = st.text_input('Collocazione', value=existing.get('Collocazione', rec['Collocazione']))
                                    new_reg = st.text_input('N. registro', value=existing.get('N. registro', rec['N. registro']))
                                    new_sbn = st.text_input('Inventario SBN', value=existing.get('Inventario SBN', rec['Inventario SBN']))
                                    new_title = st.text_input('Titolo', value=existing.get('Titolo', rec['Titolo']))
                                    new_author = st.text_input('Autore', value=existing.get('Autore', rec['Autore']))
                                    new_pub=st.text_input('Editore',value=existing.get('Editore',rec['Editore']))
                                    new_year=st.text_input('Anno (vuoto se ignoto)',value=str(existing.get('Anno',rec['Anno']) or ''))
                                    new_isbn=st.text_input('ISBN',value=existing.get('ISBN',rec['ISBN']))
                                    new_copies=st.number_input('Copie',1,9999,int(existing.get('Copie',rec['Copie'])))
                                    new_notes=st.text_area('Note',value=existing.get('Note',rec['Note']))
                                    if st.form_submit_button('Salva correzione nell’anteprima'):
                                        candidate = {'Collocazione': new_loc.strip().upper(), 'N. registro': new_reg.strip(), 'Inventario SBN': new_sbn.strip(), 'Titolo': new_title.strip(), 'Autore': new_author.strip(),'Editore':new_pub.strip(),'Anno':int(new_year) if new_year.isdecimal() else None,'ISBN':new_isbn.strip(),'Copie':int(new_copies),'Note':new_notes}
                                        if (new_year.strip() and (not new_year.isdecimal() or not 1500<=int(new_year)<=2100)) or not candidate['Titolo'] or not re.fullmatch(r'[A-Z]+-\d+(?:-\d+)*', candidate['Collocazione']):
                                            st.error('Titolo obbligatorio e collocazione nel formato D-001 (eventuali suffissi ammessi).')
                                        else:
                                            review['correzioni'][rowkey] = candidate
                                            st.success('Correzione registrata nell’anteprima; non modifica l’Excel originale.')
                            st.warning('Una correzione va ricontrollata: non equivale a confermare la validità della scheda.')
            else:
                st.success('Nessuna collocazione ripetuta rilevata.')

            with st.expander('Escludi esplicitamente registrazioni duplicate'):
                duplicate_rows={f"{r['Foglio']}|{r['Riga']}":r for r in entries if any(r['Collocazione'].casefold()==c['Collocazione'].casefold() for c in collisions)}
                choices=st.multiselect('Registrazioni da escludere (solo anteprima)',list(duplicate_rows),default=[k for k in review['esclusioni'] if k in duplicate_rows],format_func=lambda k:k+' — '+duplicate_rows[k]['Titolo'],key=f'exclusions_{digest}_{review.get("restore_revision",0)}')
                if st.button('Conferma elenco esclusioni'):
                    review['esclusioni']=choices
                    st.success('Esclusioni registrate; nessuna cancellazione dal file originale.')
            corrected = []
            for rec in entries:
                new = dict(rec)
                rowkey = f"{rec['Foglio']}|{rec['Riga']}"
                if rowkey in review['correzioni']:
                    new.update({k:v for k,v in review['correzioni'][rowkey].items() if k in REVIEW_FIELDS})
                    new['Correzione operatore'] = 'Sì'
                else:
                    new['Correzione operatore'] = 'No'
                corrected.append(new)
            # Ricontrolla le collisioni dopo le correzioni, per evitare false validazioni.
            locgroups = {}
            for rec in corrected:
                if rec['Collocazione'] and f"{rec['Foglio']}|{rec['Riga']}" not in review['esclusioni']:
                    locgroups.setdefault(rec['Collocazione'].casefold(), []).append(rec)
            current_collisions = {k for k, g in locgroups.items() if len(g) > 1}
            original_collisions = {c['Collocazione'].casefold() for c in collisions}
            original_by_row={(x['Foglio'],x['Riga']):x for x in entries}
            for rec in corrected:
                k = rec['Collocazione'].casefold()
                original = original_by_row.get((rec['Foglio'],rec['Riga']))
                oldkey = original['Collocazione'].casefold() if original else k
                decision = review['decisioni'].get(oldkey, 'Da verificare') if oldkey in original_collisions else 'Non richiesta'
                if f"{rec['Foglio']}|{rec['Riga']}" in review['esclusioni']:
                    status='Esclusa dall’operatore'
                elif rec['Correzione operatore'] == 'Sì' or k in current_collisions and k not in original_collisions:
                    status = 'Da ricontrollare'
                elif decision == 'Conferma':
                    status = 'Confermata dall’operatore'
                elif decision == 'Rinvia':
                    status = 'Sospesa'
                elif decision == 'Correggi':
                    status = 'Da ricontrollare'
                elif decision == 'Da verificare':
                    status = 'Da verificare'
                elif rec['Anomalie']:
                    status = 'Da verificare (altra anomalia)'
                else:
                    status = 'Senza anomalie locali'
                rec['Esito verifica'] = status
            st.subheader('Riepilogo del collaudo')
            counts = pd.Series([r['Esito verifica'] for r in corrected]).value_counts()
            st.dataframe(counts.rename_axis('Esito').reset_index(name='Schede'), hide_index=True, use_container_width=True)
            st.caption('Le schede senza anomalie locali non sono ancora pronte per importazione: manca il confronto con Supabase.')
            st.dataframe(pd.DataFrame(corrected), hide_index=True, use_container_width=True)
            report = io.BytesIO()
            with pd.ExcelWriter(report, engine='openpyxl') as writer:
                pd.DataFrame(corrected).to_excel(writer, index=False, sheet_name='Anteprima corretta')
                if collisions:
                    pd.DataFrame([{**c, 'Decisione operatore': review['decisioni'].get(c['Collocazione'].casefold(), 'Da verificare')} for c in collisions]).to_excel(writer, index=False, sheet_name='Collocazioni ripetute')
                if issues:
                    pd.DataFrame({'Fogli da verificare': issues}).to_excel(writer, index=False, sheet_name='Fogli da verificare')
                for ws in writer.sheets.values():
                    for row in ws.iter_rows():
                        for cell in row:
                            if cell.data_type=='f': cell.data_type='s'
            st.download_button('⬇️ Scarica report Excel del collaudo', report.getvalue(), file_name='collaudo_isma_046.xlsx', mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            payload = {'versione': '0.4.6', 'sha256_excel': digest, 'nome_excel': uploaded.name, 'decisioni': review['decisioni'], 'correzioni': review['correzioni'], 'esclusioni': review['esclusioni']}
            st.download_button('💾 Salva decisioni e correzioni (JSON)', json.dumps(payload, ensure_ascii=False, indent=2).encode('utf-8'), file_name='verifiche_isma_046.json', mime='application/json')
            st.warning('IMPORTAZIONE DISABILITATA: nessuna scheda viene scritta in Supabase. Il report non sostituisce la verifica di duplicati e vincoli del database.')
        except Exception as exc:
            st.error('Lettura del file non riuscita. Verifica il formato Excel e le intestazioni.')
            st.caption(f'Dettaglio tecnico per il collaudo: {type(exc).__name__}: {exc}')

elif page=='🏷️ Etichette':
    st.header('Etichette per libri e periodici')
    st.caption('Generazione PDF A4 per stampa. Misure regolabili: verificare il primo foglio su carta normale prima di usare adesivi.')
    label_type=st.selectbox('Tipo di etichetta',['Dorso','Inventario','Fascicolo'])
    model=st.selectbox('Formato originale',['Strette','Larghe','Intermedie'])
    search=st.text_input('Cerca per titolo o collocazione (almeno 2 caratteri)',key='labels_search')
    records=[]
    if len(search.strip())>=2:
        like='%'+search.strip()+'%'
        if label_type=='Fascicolo':
            records=options("SELECT i.id, i.location, j.title, CAST('' AS TEXT) AS register_number FROM issues i JOIN journals j ON j.id=i.journal_id WHERE i.location ILIKE ? OR j.title ILIKE ? ORDER BY i.location LIMIT 100",(like,like))
        else:
            records=options('SELECT id,location,title,register_number,sbn_inventory FROM books WHERE location ILIKE ? OR title ILIKE ? ORDER BY location LIMIT 100',(like,like))
    basket=st.session_state.setdefault('label_basket46_'+label_type,{})
    if records:
        selected_ids=st.multiselect('Seleziona le schede da stampare',options=[r['id'] for r in records],format_func=lambda v:next((str(r['location'])+' - '+str(r['title']) for r in records if r['id']==v),str(v)))
        if st.button('Aggiungi alla lista di stampa'):
            basket.update({r['id']:r for r in records if r['id'] in selected_ids})
    elif search.strip():
        st.info('Nessuna scheda trovata. Affina la ricerca.')
    else:
        st.info('Cerca un libro o fascicolo per preparare le etichette.')
    if basket:
        st.subheader(f'Lista di stampa: {len(basket)} etichette')
        remove=st.multiselect('Rimuovi dalla lista',list(basket),format_func=lambda k:str(basket[k]['location'])+' — '+str(basket[k]['title']))
        a,b=st.columns(2)
        if a.button('Rimuovi selezionate'):
            for k in remove: basket.pop(k,None)
            st.rerun()
        if b.button('Svuota lista'):
            basket.clear();st.rerun()
        chosen=list(basket.values())
        w0,h0,c0,r0,l0,t0,_,_,_,_=LABEL_MODELS[model]
        with st.expander('Regolazione misure di stampa (mm)'):
            a,b,c=st.columns(3)
            width=a.number_input('Larghezza etichetta',5.0,100.0,w0,step=0.1,key='lw'+model)
            height=b.number_input('Altezza etichetta',10.0,100.0,h0,step=0.1,key='lh'+model)
            cols=c.number_input('Colonne per foglio',1,20,c0,key='lc'+model)
            d,e,f=st.columns(3)
            rows=d.number_input('Righe per foglio',1,30,r0,key='lr'+model)
            left=e.number_input('Margine sinistro',0.0,60.0,l0,key='ll'+model)
            top=f.number_input('Margine superiore',0.0,60.0,t0,key='lt'+model)
            gx,gy=st.columns(2)
            gap_x=gx.number_input('Spazio orizzontale',0.0,30.0,0.0,key='lgx'+model)
            gap_y=gy.number_input('Spazio verticale',0.0,30.0,0.0,key='lgy'+model)
        if chosen:
            try:
                pdf_data=build_labels_pdf(chosen,width,height,cols,rows,left,top,gap_x,gap_y,label_type,model)
                st.download_button('⬇️ Scarica PDF etichette',pdf_data,file_name='etichette_isma.pdf',mime='application/pdf')
            except ValueError as exc:st.error(str(exc))
    st.warning('Modelli ispirati al file Excel originale. Misure provvisorie: stampa in scala 100% senza adattamento; verifica fisicamente prima di usare le etichette adesive.')

elif page=='📤 Esporta Excel':
    st.header('Esportazione dati in Excel')
    st.caption('Scarica un archivio in formato XLSX. Contiene anche recapiti e note: conservarlo in modo protetto.')
    st.subheader('Riepilogo registrazioni')
    table_names={'Monografie':'books','Testate':'journals','Fascicoli':'issues','Articoli':'articles','Utenti':'readers','Prestiti':'loans'}
    counts={label:int(fetch(f'SELECT COUNT(*) AS n FROM {table}').iloc[0,0]) for label,table in table_names.items()}
    st.dataframe(pd.DataFrame([{'Archivio':k,'Registrazioni attuali':v} for k,v in counts.items()]),hide_index=True,use_container_width=True)
    st.caption('I conteggi si riferiscono al database Supabase condiviso.')
    datasets={
      'Monografie':"""SELECT id AS "ID",title AS "Titolo",author AS "Autore",isbn AS "ISBN",publisher AS "Editore",year AS "Anno",subject AS "Soggetto",classification AS "Classificazione",section AS "Sezione",location AS "Collocazione",register_number AS "N. registro inventariale",sbn_inventory AS "Inventario SBN",register_source AS "Registro di provenienza",work_group AS "Codice opera multivolume",volume_label AS "Volume",copies AS "Copie",CASE WHEN withdrawn<>0 THEN 0 ELSE GREATEST(0,copies-(SELECT COUNT(*) FROM loans l WHERE l.book_id=books.id AND l.returned_at IS NULL)) END AS "Disponibili",notes AS "Note",withdrawn AS "Dismesso" FROM books ORDER BY section,location""",
      'Testate':"""SELECT id AS "ID",journal_code AS "Codice testata",title AS "Titolo testata",subtitle AS "Sottotitolo",publisher AS "Editore",place AS "Luogo",start_year AS "Anno inizio",end_year AS "Anno fine",issn AS "ISSN",location AS "Collocazione",notes AS "Note" FROM journals ORDER BY journal_code""",
      'Fascicoli':"""SELECT i.id AS "ID",j.journal_code AS "Codice testata",j.title AS "Titolo testata",i.issue_code AS "Progressivo fascicolo",i.location AS "Collocazione fascicolo",i.year AS "Anno",i.volume AS "Volume",i.number AS "Numero pubblicato",i.issue_date AS "Data",i.pages AS "Pagine",i.conservation AS "Conservazione",i.loanable AS "Prestabile",CASE WHEN EXISTS (SELECT 1 FROM loans l WHERE l.issue_id=i.id AND l.returned_at IS NULL) THEN 'In prestito' WHEN i.availability='Disponibile' AND NOT i.loanable THEN 'Solo consultazione' ELSE i.availability END AS "Disponibilità",i.conservation_notes AS "Note conservazione",i.notes AS "Note" FROM issues i JOIN journals j ON j.id=i.journal_id ORDER BY j.journal_code,i.location""",
      'Articoli':"""SELECT a.id AS "ID",j.journal_code AS "Codice testata",j.title AS "Titolo testata",i.location AS "Collocazione fascicolo",i.issue_code AS "Progressivo fascicolo",i.year AS "Anno fascicolo",i.number AS "Numero pubblicato",a.article_code AS "Progressivo articolo",CASE WHEN i.location IS NOT NULL AND TRIM(i.location)<>'' AND a.article_code IS NOT NULL AND TRIM(a.article_code)<>'' THEN i.location||'-'||a.article_code ELSE NULL END AS "Codice articolo completo",a.title AS "Titolo articolo",a.author AS "Autori",a.pages AS "Pagine",a.keywords AS "Parole chiave",a.dewey AS "Dewey",a.notes AS "Note" FROM articles a JOIN issues i ON i.id=a.issue_id JOIN journals j ON j.id=i.journal_id ORDER BY j.journal_code,i.location,a.article_code""",
      'Utenti':"""SELECT id AS "ID",last_name AS "Cognome",first_name AS "Nome",reader_type AS "Tipologia utente",course AS "Corso",office AS "Ufficio",phone AS "Telefono",email AS "Email",other_contacts AS "Altri recapiti",notes AS "Note",reminders_enabled AS "Promemoria predisposti" FROM readers ORDER BY last_name,first_name""",
      'Prestiti':"""SELECT l.id AS "ID",CASE WHEN l.issue_id IS NULL THEN 'Monografia' ELSE 'Fascicolo' END AS "Tipologia",COALESCE(b.title,j.title || ' / ' || COALESCE(i.issue_code,i.id::text)) AS "Titolo",COALESCE(b.location,i.location) AS "Collocazione",r.last_name AS "Cognome utente",r.first_name AS "Nome utente",l.loan_date AS "Data prestito",l.due_date AS "Scadenza",l.returned_at AS "Restituzione",l.renewals AS "Rinnovi" FROM loans l LEFT JOIN books b ON b.id=l.book_id LEFT JOIN issues i ON i.id=l.issue_id LEFT JOIN journals j ON j.id=i.journal_id JOIN readers r ON r.id=l.reader_id ORDER BY l.loan_date DESC""",
    }
    chosen=st.selectbox('Dati da esportare',['Archivio completo']+list(datasets))
    if st.button('Prepara file Excel'):
        st.info('Preparazione del file Excel in corso…')
        from openpyxl.styles import Font,PatternFill,Alignment
        buffer=io.BytesIO()
        with pd.ExcelWriter(buffer,engine='openpyxl') as writer:
            names=datasets if chosen=='Archivio completo' else {chosen:datasets[chosen]}
            for name,sql in names.items():
                frame=fetch(sql)
                for col in frame.columns:
                    if any(t in col.lower() for t in ('isbn','issn','collocazione','inventario','registro','codice','progressivo','telefono')):
                        frame[col]=frame[col].astype('string')
                if name=='Prestiti':
                    for col in ('Data prestito','Scadenza','Restituzione'):
                        frame[col]=pd.to_datetime(frame[col],errors='coerce')
                    frame['Stato']=['Concluso' if pd.notna(r) else 'Scaduto' if pd.notna(d) and d.date()<date.today() else 'Attivo' for r,d in zip(frame['Restituzione'],frame['Scadenza'])]
                frame.to_excel(writer,sheet_name=name,index=False)
                ws=writer.sheets[name]
                for cells in ws.iter_rows(min_row=2):
                    for cell in cells:
                        if cell.data_type=='f': cell.data_type='s' 
                ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
                for cell in ws[1]:
                    cell.fill=PatternFill('solid',fgColor='17365D');cell.font=Font(color='FFFFFF',bold=True);cell.alignment=Alignment(wrap_text=True,vertical='center')
                ws.row_dimensions[1].height=32
                for cells in ws.columns:
                    letter=cells[0].column_letter
                    ws.column_dimensions[letter].width=min(55,max(16,max(len(str(c.value or '')) for c in list(cells)[:150])+2))
                    if cells[0].value in ('Data prestito','Scadenza','Restituzione'):
                        for cell in list(cells)[1:]: cell.number_format='DD/MM/YYYY'
                    if any(t in str(cells[0].value).lower() for t in ('isbn','issn','collocazione','inventario','registro','codice','progressivo','telefono')):
                        for cell in list(cells)[1:]:cell.number_format='@'
        st.session_state['export46']=(chosen,buffer.getvalue())
    if st.session_state.get('export46', (None,None))[0]==chosen:
        st.download_button('⬇️ Scarica Excel',st.session_state['export46'][1],file_name='biblioteca_isma_collaudo_v046_'+date.today().isoformat()+'.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    st.info('Questa esportazione non sostituisce il backup tecnico del database.')
    st.info('Backup PostgreSQL: da configurare e verificare separatamente. Non è disponibile la copia SQLite della vecchia demo.')

else:
    st.header('Informazioni sul prototipo')
    st.write('Versione 0.4.6: prestiti fascicoli e monografie; anteprima Excel, conferma/correzione/rinvio, report e salvataggio verifiche senza scrittura. Ricerca monografie semplice e avanzata, recupero ISBN e consultazione delle classi Dewey principali. Database demo aggiornato.')
    st.write('Non ancora implementati o validati: backup e ripristino, importazione definitiva Access/Excel/SBN, tavole Dewey dettagliate, registro operazioni, promemoria email e revisione sicurezza per dati reali.')
    st.info('Per la versione operativa serviranno verifiche di autorizzazione, sicurezza e trattamento dei dati dell’Amministrazione.')

# Reopen once, after refreshing the underlying page.
if st.session_state.pop("reopen_record46",False) and st.session_state.get("record45"):
    record_dialog()
