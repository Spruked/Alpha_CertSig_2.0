"""Native operator account service. Explicitly disabled by default.

No payment processing, contract execution, license activation or automatic approval.
Run behind the existing HTTPS tunnel only after qualification.
"""
from __future__ import annotations
import base64
import contextlib
import hashlib
import hmac
import html
import json
import os
import re
import secrets
import sqlite3
import time
from pathlib import Path
from urllib.parse import parse_qs
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, FileResponse, RedirectResponse, JSONResponse
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
from .finance import quote

ROOT = Path(__file__).resolve().parent.parent
DIST = Path(os.environ.get("ACS_DIST", str(ROOT / "frontend" / "dist"))).resolve()
DATA = Path(os.environ.get("ACS_DATA", str(ROOT / "backend" / "data"))).resolve()
ORIGIN = os.environ.get("ACS_ORIGIN", "https://alphacertsig.com").rstrip("/")
ENABLED = os.environ.get("ACS_ACCOUNT_ENABLED") == "true"
KEY = os.environ.get("ACS_ACCOUNT_KEY", "")
APP = FastAPI(title="Alpha CertSig Elite", docs_url=None, redoc_url=None, openapi_url=None)
COOKIE = "__Host-acs_session"
TTL = 8*3600
MAX_BODY = 32768
PRIVATE = ("dashboard","application","application-status","references","financing",
           "agreements","payments","license","resources")

def esc(value):
    return html.escape(str(value), quote=True)

def secret_hash(value):
    return hashlib.sha256(value.encode()).hexdigest()

def email_index(value):
    return hmac.new(key_bytes(), value.encode(), hashlib.sha256).hexdigest()

def key_bytes():
    try:
        key = bytes.fromhex(KEY)
    except ValueError:
        raise RuntimeError("Invalid ACS_ACCOUNT_KEY") from None
    if len(key) != 32:
        raise RuntimeError("ACS_ACCOUNT_KEY must be 32 random bytes encoded as hex")
    return key

def encrypt(value, context):
    nonce=secrets.token_bytes(12)
    data=json.dumps(value, ensure_ascii=False, separators=(",",":")).encode()
    return nonce+ChaCha20Poly1305(key_bytes()).encrypt(nonce,data,context.encode())

def decrypt(blob, context):
    return json.loads(ChaCha20Poly1305(key_bytes()).decrypt(blob[:12],blob[12:],context.encode()))

@contextlib.contextmanager
def db():
    DATA.mkdir(mode=0o700, parents=True, exist_ok=True)
    path=DATA/"accounts.sqlite3"
    fd=os.open(path,os.O_CREAT|os.O_RDWR,0o600)
    os.close(fd)
    os.chmod(path,0o600)
    conn=sqlite3.connect(path,timeout=10)
    conn.row_factory=sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()

def init():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS accounts(
          id TEXT PRIMARY KEY,email_hash TEXT UNIQUE NOT NULL,email BLOB NOT NULL,
          salt TEXT NOT NULL,password TEXT NOT NULL,verified INTEGER NOT NULL DEFAULT 0,
          verification_hash TEXT,verification_expires INTEGER NOT NULL DEFAULT 0, preferences BLOB);
        CREATE TABLE IF NOT EXISTS sessions(
          token TEXT PRIMARY KEY,account TEXT NOT NULL REFERENCES accounts(id),
          csrf TEXT NOT NULL,expires INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS applications(
          account TEXT PRIMARY KEY REFERENCES accounts(id),
          profile BLOB NOT NULL,references_blob BLOB,status TEXT NOT NULL DEFAULT 'draft',
          updated INTEGER NOT NULL, decision_reason BLOB);
        CREATE TABLE IF NOT EXISTS attempts(
          scope TEXT PRIMARY KEY, window INTEGER NOT NULL, count INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS events(
          id INTEGER PRIMARY KEY AUTOINCREMENT, account TEXT NOT NULL,
          action TEXT NOT NULL, actor TEXT NOT NULL, at INTEGER NOT NULL);
        """)

def require_enabled():
    if not ENABLED:
        raise HTTPException(503,"Operator account service is not open.")
    if not ORIGIN.startswith("https://"):
        raise HTTPException(503,"HTTPS configuration required.")
    key_bytes()
    init()

def event(c, account, action, actor):
    c.execute("INSERT INTO events(account,action,actor,at) VALUES(?,?,?,?)",
              (account,action,actor,int(time.time())))

def password_hash(password,salt):
    return hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),
                          n=2**15,r=8,p=1,dklen=32,maxmem=64*1024*1024).hex()

def throttle(scope,limit=8):
    now=int(time.time())
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        c.execute("DELETE FROM attempts WHERE window<?",(now-3600,))
        row=c.execute("SELECT * FROM attempts WHERE scope=?",(scope,)).fetchone()
        if row and row["count"]>=limit:
            raise HTTPException(429,"Try again later.")
        c.execute("INSERT INTO attempts VALUES(?,?,1) ON CONFLICT(scope) DO UPDATE SET count=count+1",
                  (scope,now))

async def form(request):
    if request.headers.get("origin") != ORIGIN:
        raise HTTPException(403,"Invalid request origin.")
    if not request.headers.get("content-type","").startswith("application/x-www-form-urlencoded"):
        raise HTTPException(415,"Invalid form format.")
    chunks=[]; size=0
    async for chunk in request.stream():
        size+=len(chunk)
        if size>MAX_BODY:
            raise HTTPException(413,"Form too large.")
        chunks.append(chunk)
    try:
        parsed=parse_qs(b"".join(chunks).decode("utf-8"),keep_blank_values=True,max_num_fields=100)
    except (ValueError,UnicodeError):
        raise HTTPException(400,"Invalid form.") from None
    if any(len(v)!=1 for v in parsed.values()):
        raise HTTPException(400,"Duplicate fields.")
    return {k:v[0] for k,v in parsed.items()}

def session(request):
    require_enabled()
    token=request.cookies.get(COOKIE,"")
    if not token or len(token)>200:
        raise HTTPException(401,"Sign in required.")
    with db() as c:
        row=c.execute("""SELECT s.* FROM sessions s JOIN accounts a ON s.account=a.id
                         WHERE token=? AND expires>? AND a.verified=1""",
                      (secret_hash(token),int(time.time()))).fetchone()
    if not row:
        raise HTTPException(401,"Sign in required.")
    return dict(row)

def csrf(s,data):
    if not hmac.compare_digest(s["csrf"],data.get("csrf","")):
        raise HTTPException(403,"Invalid form token.")

def page(title,body,status=200,private=True):
    nav='<a href="/">Home</a> · <a href="/operators">Operators</a> · <a href="/financing">Financing</a> · <a href="/account/dashboard">Account</a>'
    markup='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>'+esc(title)+' | Alpha CertSig Elite</title><link rel="stylesheet" href="/account-style.css"></head><body><header><a href="/"><img src="/alpha-crest.png" alt="Alpha CertSig Elite" width="48" height="48"></a><nav aria-label="Account navigation">'+nav+'</nav></header><main><h1>'+esc(title)+'</h1>'+body+'</main><footer>Pro Prime Series AI LLC · Operator program</footer></body></html>'
    return HTMLResponse(markup,status_code=status,headers={"Cache-Control":"no-store","X-Robots-Tag":"noindex, nofollow","Content-Security-Policy":"default-src 'none'; style-src 'self'; img-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'","Referrer-Policy":"no-referrer","X-Content-Type-Options":"nosniff"})

def input_field(name,label,value="",kind="text",required=True,maxlength=200):
    return '<label for="'+esc(name)+'">'+esc(label)+'</label><input id="'+esc(name)+'" name="'+esc(name)+'" type="'+kind+'" maxlength="'+str(maxlength)+'" value="'+esc(value)+'"'+(' required' if required else '')+'>'

def form_tag(path,s=None):
    return '<form method="post" action="'+esc(path)+'">'+('<input type="hidden" name="csrf" value="'+esc(s["csrf"])+'">' if s else '')

def close_form(label):
    return '<button type="submit">'+esc(label)+'</button></form>'

def login_page():
    return page("Operator sign in",form_tag("/account/login")+input_field("email","Email",kind="email",maxlength=254)+input_field("password","Password",kind="password",maxlength=128)+close_form("Sign in")+'<p><a href="/account/register">Create an account</a></p>')

@APP.exception_handler(HTTPException)
async def error_page(request,exc):
    if request.url.path.startswith("/account"):
        if exc.status_code==401:
            return RedirectResponse("/account/login",303,headers={"Cache-Control":"no-store"})
        return page("Request unavailable","<p>"+esc(exc.detail)+"</p><p><a href='/account/dashboard'>Return to account</a></p>",exc.status_code)
    return JSONResponse({"detail":exc.detail},status_code=exc.status_code,headers=exc.headers)

@APP.get("/account/register")
def register_page(request:Request):
    if not ENABLED:
        return page("Account registration","<p>Operator applications require a verified account. Registration is not currently open.</p>",503)
    require_enabled()
    preference=preferences(request.query_params.get("down",""),request.query_params.get("term",""))
    hidden='<input type="hidden" name="preferred_down" value="'+esc(preference.get("down",""))+'"><input type="hidden" name="preferred_term" value="'+esc(preference.get("term",""))+'">'
    return page("Create an operator account","<p>Account creation is not operator approval. Do not send confidential intellectual property or identity documents here. A verification code must be delivered to your email through an authorized administrator.</p>"+form_tag("/account/register")+hidden+input_field("email","Email",kind="email",maxlength=254)+input_field("password","Password (12–128 characters)",kind="password",maxlength=128)+'<label><input type="checkbox" name="consent" value="yes" required> I acknowledge the applicable approved privacy notice and account terms.</label>'+close_form("Create account")+'<p><a href="/account/verify">Verify email</a></p>')

@APP.post("/account/register")
async def register(request:Request):
    require_enabled(); f=await form(request)
    email=f.get("email","").strip().lower(); password=f.get("password","")
    throttle("register:"+secret_hash(request.client.host if request.client else "unknown"),20)
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email) or len(email)>254 or not 12<=len(password)<=128 or f.get("consent")!="yes":
        raise HTTPException(400,"Valid email, password and acknowledgment required.")
    pref=preferences(f.get("preferred_down",""),f.get("preferred_term",""))
    ident=secrets.token_hex(16); salt=secrets.token_hex(16)
    digest=password_hash(password,salt)
    with db() as c:
        cur=c.execute("INSERT OR IGNORE INTO accounts(id,email_hash,email,salt,password,preferences) VALUES(?,?,?,?,?,?)",
                      (ident,email_index(email),encrypt(email,ident+":email"),salt,digest,encrypt(pref,ident+":preferences")))
        if cur.rowcount: event(c,ident,"registered","applicant")
    return page("Registration received","<p>If the account is eligible, an authorized administrator will arrange email verification. No operator authority has been granted.</p><a href='/account/verify'>Enter verification code</a>")

@APP.get("/account/verify")
def verify_page():
    require_enabled()
    return page("Verify email",form_tag("/account/verify")+input_field("email","Email",kind="email",maxlength=254)+input_field("code","Verification code",maxlength=128)+close_form("Verify"))

@APP.post("/account/verify")
async def verify(request:Request):
    require_enabled(); f=await form(request)
    email=f.get("email","").strip().lower()
    throttle("verify:"+email_index(email))
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        row=c.execute("SELECT * FROM accounts WHERE email_hash=?",(email_index(email),)).fetchone()
        if not row or not row["verification_hash"] or row["verification_expires"]<time.time() or not hmac.compare_digest(row["verification_hash"],secret_hash(f.get("code",""))):
            raise HTTPException(400,"Invalid or expired verification code.")
        c.execute("UPDATE accounts SET verified=1,verification_hash=NULL,verification_expires=0 WHERE id=?",(row["id"],))
        event(c,row["id"],"email_verified","applicant")
    return RedirectResponse("/account/login",303)

@APP.get("/account/login")
def login():
    require_enabled(); return login_page()

@APP.post("/account/login")
async def login_submit(request:Request):
    require_enabled(); f=await form(request)
    email=f.get("email","").strip().lower()
    throttle("login-email:"+email_index(email)); throttle("login-ip:"+secret_hash(request.client.host if request.client else "unknown"),60)
    password=f.get("password","")
    if len(password)>128: raise HTTPException(400,"Invalid credentials.")
    with db() as c:
        row=c.execute("SELECT * FROM accounts WHERE email_hash=?",(email_index(email),)).fetchone()
        actual=password_hash(password,row["salt"] if row else "00"*16)
        if not row or not hmac.compare_digest(actual,row["password"]) or not row["verified"]:
            raise HTTPException(400,"Invalid credentials or email not verified.")
        token=secrets.token_urlsafe(32); expiry=int(time.time())+TTL
        c.execute("DELETE FROM sessions WHERE expires<=?",(int(time.time()),))
        c.execute("INSERT INTO sessions VALUES(?,?,?,?)",(secret_hash(token),row["id"],secrets.token_urlsafe(32),expiry))
        event(c,row["id"],"login","applicant")
    response=RedirectResponse("/account/dashboard",303,headers={"Cache-Control":"no-store"})
    response.set_cookie(COOKIE,token,max_age=TTL,secure=True,httponly=True,samesite="strict",path="/")
    return response

@APP.post("/account/logout")
async def logout(request:Request):
    s=session(request); f=await form(request); csrf(s,f)
    with db() as c: c.execute("DELETE FROM sessions WHERE token=?",(s["token"],))
    response=RedirectResponse("/account/login",303,headers={"Cache-Control":"no-store"})
    response.delete_cookie(COOKIE,path="/",secure=True,httponly=True,samesite="strict")
    return response

FIELDS={"legal_name":"Full legal name","phone":"Telephone","address":"Business / mailing address","business_name":"Business legal name or proposed name","dba":"DBA (if applicable)","entity":"Entity type","registration":"Registration number (if applicable)","jurisdiction":"Operating jurisdiction","experience":"Relevant professional experience","services":"Intended services and customer groups","technical":"Technical environment and readiness","capacity":"Repayment capacity summary (financing only)"}

def preferences(down,term):
    """Untrusted, nonbinding calculator preferences, never a purchase price."""
    if re.fullmatch(r"[0-9]{1,10}",str(down)) and str(term) in ("6","12","18","0"):
        return {"down":int(down),"term":int(term)}
    return {}

def get_application(account):
    with db() as c: return c.execute("SELECT * FROM applications WHERE account=?",(account,)).fetchone()

def profile_for(row,ident):
    return decrypt(row["profile"],ident+":profile") if row else {}

def money(n):
    return "$"+format(n/100,",.2f")

@APP.get("/account/{section}")
def account_section(section:str,request:Request):
    if section not in PRIVATE: raise HTTPException(404,"Unknown account page.")
    s=session(request); ident=s["account"]; row=get_application(ident)
    status=row["status"] if row else "not started"
    if section=="dashboard":
        links="".join('<li><a href="/account/'+x+'">'+esc(x.replace("-"," ").title())+'</a></li>' for x in PRIVATE if x!="dashboard")
        return page("Operator dashboard","<p>Application status: "+esc(status)+"</p><ul>"+links+"</ul>"+form_tag("/account/logout",s)+close_form("Sign out"))
    if section=="application":
        p=profile_for(row,ident)
        if not row:
            with db() as c: saved=c.execute("SELECT preferences FROM accounts WHERE id=?",(ident,)).fetchone()
            pref=decrypt(saved["preferences"],ident+":preferences") if saved and saved["preferences"] else {}
            if pref:
                p["method"]="finance" if pref["term"] else "cash"
                p["desired_down"]=format(pref["down"]/100,".2f")
                p["desired_term"]=str(pref["term"] or 12)
        if status not in ("not started","draft","information_required"):
            return page("Operator application","<p>Application status: "+esc(status)+". Editing is closed during review.</p>")
        body=form_tag("/account/application",s)
        for k,label in FIELDS.items(): body+=input_field(k,label,p.get(k,""),required=k not in ("dba","registration","capacity"),maxlength=1000 if k in ("experience","services","technical","capacity") else 200)
        method=p.get("method","cash")
        body+='<label for="method">Purchase method</label><select id="method" name="method"><option value="cash"'+(" selected" if method=="cash" else "")+'>Paid in full</option><option value="finance"'+(" selected" if method=="finance" else "")+'>Financing</option></select>'
        body+=input_field("desired_down","Proposed down payment in dollars (financing only)",p.get("desired_down",""),required=False,maxlength=12)
        selected=p.get("desired_term","12")
        body+='<label for="desired_term">Preferred term (financing only)</label><select id="desired_term" name="desired_term">'+"".join('<option value="'+str(n)+'"'+(" selected" if str(n)==selected else "")+'>'+str(n)+' months</option>' for n in (6,12,18))+"</select>"
        body+='<p>These preferences are nonbinding. The minimum down payment will be calculated using the approved license price, not your illustrative calculator price.</p>'
        body+='<label><input type="checkbox" name="attest" value="yes" required> I attest that the information is accurate and acknowledge operator approval is discretionary and subject to applicable standards.</label>'
        return page("Operator application",body+close_form("Save application draft")+'<p><a href="/account/references">Financing references</a> · <a href="/account/application-status">Review and submit</a></p>')
    if section=="references":
        if not row or status not in ("draft","information_required") or profile_for(row,ident).get("method")!="finance":
            return page("Financing references","<p>References are required for financing applications and may be supplied while an eligible draft is editable.</p>")
        refs=decrypt(row["references_blob"],ident+":references") if row["references_blob"] else [{} for _ in range(10)]
        body="<p>Ten friends, relatives or coworkers. Obtain their permission before submitting. They are not guarantors.</p>"+form_tag("/account/references",s)
        for i in range(10):
            ref=refs[i]; body+="<fieldset><legend>Reference "+str(i+1)+"</legend>"
            for k,label in (("name","Name"),("relationship","Relationship"),("length","Length of acquaintance"),("phone","Telephone"),("email","Email (optional)")):
                body+=input_field(str(i)+"_"+k,label,ref.get(k,""),required=k!="email",maxlength=200)
            body+='<label><input type="checkbox" name="'+str(i)+'_consent" value="yes" required> Permission to contact obtained.</label></fieldset>'
        return page("Financing references",body+close_form("Save ten references"))
    if section=="application-status":
        body="<p>Application status: "+esc(status)+"</p>"
        if row and status in ("draft","information_required"):
            body+='<p>Review your application and any financing references before submitting.</p>'+form_tag("/account/submit",s)+close_form("Submit for review")
        return page("Application status",body)
    if section=="financing":
        p=profile_for(row,ident)
        summary="<p>Selected preference: "+esc(p.get("desired_term","not selected"))+" months; proposed down payment: $"+esc(p.get("desired_down","not selected"))+".</p>" if p.get("method")=="finance" else ""
        return page("Financing agreement",summary+"<p>Minimum 25% of license price down. Six, twelve or eighteen months; total administrative fees $388, $688 or $988. No periodic interest. These fees are financing costs.</p><p>Binding quotes and contract execution are not enabled until commercial prices, terms and disclosures are approved.</p><a href='/payment-calculator'>Illustrative calculator</a>")
    if section=="agreements":
        return page("Operator agreements","<p>No executed agreements are available. Operator licensing and financing agreements require approved terms, human qualification and a qualified signature service.</p>")
    if section=="payments":
        return page("Payments","<p>Payment processing is not enabled. No balance or payment obligation is created by this application.</p>")
    if section=="license":
        return page("Operator license","<p>No operator license is activated by account registration or application approval. Separate contract, payment and onboarding qualification are required.</p>")
    return page("Operator resources","<p><a href='/operator-manual'>Operator manual preview</a> · <a href='/business-integrity'>Business integrity</a></p>")

@APP.post("/account/application")
async def save_profile(request:Request):
    s=session(request); f=await form(request); csrf(s,f); ident=s["account"]
    p={k:f.get(k,"").strip() for k in FIELDS}
    method=f.get("method")
    if method not in ("cash","finance") or f.get("attest")!="yes": raise HTTPException(400,"Purchase method and attestation required.")
    for k,v in p.items():
        limit=1000 if k in ("experience","services","technical","capacity") else 200
        if len(v)>limit or (not v and k not in ("dba","registration","capacity")): raise HTTPException(400,"Complete required profile fields.")
    if method=="finance" and not p["capacity"]: raise HTTPException(400,"Repayment capacity summary required.")
    if method=="finance":
        desired=f.get("desired_down","").strip(); term=f.get("desired_term","12")
        if (desired and not re.fullmatch(r"[0-9]{1,8}(?:\\.[0-9]{1,2})?",desired)) or term not in ("6","12","18"):
            raise HTTPException(400,"Invalid financing preferences.")
        p["desired_down"]=desired;p["desired_term"]=term
    p["method"]=method;p["attested"]=True
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        old=c.execute("SELECT status FROM applications WHERE account=?",(ident,)).fetchone()
        if old and old["status"] not in ("draft","information_required"): raise HTTPException(409,"Application locked.")
        c.execute("""INSERT INTO applications(account,profile,status,updated) VALUES(?,?,'draft',?)
          ON CONFLICT(account) DO UPDATE SET profile=excluded.profile,status='draft',updated=excluded.updated,
          references_blob=CASE WHEN ?='cash' THEN NULL ELSE applications.references_blob END""",
          (ident,encrypt(p,ident+":profile"),int(time.time()),method))
        event(c,ident,"profile_saved","applicant")
    return RedirectResponse("/account/references" if method=="finance" else "/account/application-status",303)

@APP.post("/account/references")
async def save_references(request:Request):
    s=session(request); f=await form(request); csrf(s,f); ident=s["account"]; refs=[]
    for i in range(10):
        ref={k:f.get(str(i)+"_"+k,"").strip() for k in ("name","relationship","length","phone","email")}
        if any(not ref[k] for k in ("name","relationship","length","phone")) or any(len(v)>200 for v in ref.values()) or f.get(str(i)+"_consent")!="yes":
            raise HTTPException(400,"Ten complete, consented references required.")
        ref["consent"]=True; refs.append(ref)
    if len({(x["name"].casefold(),re.sub(r"\D","",x["phone"])) for x in refs})!=10:
        raise HTTPException(400,"Ten distinct references required.")
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        row=c.execute("SELECT * FROM applications WHERE account=?",(ident,)).fetchone()
        if not row or row["status"] not in ("draft","information_required") or profile_for(row,ident)["method"]!="finance": raise HTTPException(409,"Application not editable.")
        c.execute("UPDATE applications SET references_blob=?,updated=? WHERE account=?",(encrypt(refs,ident+":references"),int(time.time()),ident))
        event(c,ident,"references_saved","applicant")
    return RedirectResponse("/account/application-status",303)

@APP.post("/account/submit")
async def submit(request:Request):
    s=session(request);f=await form(request);csrf(s,f);ident=s["account"]
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        row=c.execute("SELECT * FROM applications WHERE account=?",(ident,)).fetchone()
        if not row or row["status"] not in ("draft","information_required"): raise HTTPException(409,"No editable application.")
        p=profile_for(row,ident)
        if p["method"]=="finance" and (not row["references_blob"] or len(decrypt(row["references_blob"],ident+":references"))!=10):
            raise HTTPException(400,"Ten references required before submission.")
        c.execute("UPDATE applications SET status='submitted',updated=? WHERE account=?",(int(time.time()),ident))
        event(c,ident,"submitted","applicant")
    return RedirectResponse("/account/application-status",303)

@APP.get("/api/account/status")
def health():
    return {"ok":True,"account_service_enabled":ENABLED,"payments_enabled":False,"issuance_enabled":False}

def public_site(path:str):
    if path.startswith(("account/","api/","admin/")) or path in ("account","api","admin"):
        raise HTTPException(404,"Unavailable.")
    if path.startswith("/") or "\\" in path or any(x in (".","..") for x in path.split("/")):
        raise HTTPException(404,"Unavailable.")
    if path.endswith("/") and path.strip("/"):
        return RedirectResponse("/"+path.strip("/"),301)
    if not DIST.is_dir():
        raise HTTPException(503,"Frontend not built.")
    for candidate in ([DIST/"index.html"] if not path else [DIST/path,DIST/(path+".html"),DIST/path/"index.html"]):
        resolved=candidate.resolve()
        if DIST in resolved.parents and resolved.is_file():
            return FileResponse(resolved)
    notfound=DIST/"404.html"
    return FileResponse(notfound,status_code=404) if notfound.is_file() else HTMLResponse("Not found",status_code=404)
