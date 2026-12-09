"""Loopback-only UI login sessions and optional verified Google OIDC desktop login.

These sessions guard the local web UI. They DO NOT authenticate other farm workers or
make NAS shares trustworthy. Apple requires a separately hosted HTTPS broker.
"""
from __future__ import annotations
from pathlib import Path
from datetime import datetime, timezone, timedelta
from http.cookies import SimpleCookie
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import base64, hashlib, json, os, re, secrets, threading, time

SESSION_COOKIE='renderfarm_local_session'
MAX_DAYS=30
PENDING_SECONDS=8*60
GOOGLE_AUTHORIZE='https://accounts.google.com/o/oauth2/v2/auth'
GOOGLE_TOKEN='https://oauth2.googleapis.com/token'


def _hash(token): return hashlib.sha256(token.encode('ascii')).hexdigest()
def _now(): return time.time()
def _parse_cookie(header):
    c=SimpleCookie()
    try:c.load(header or '')
    except Exception:return ''
    morsel=c.get(SESSION_COOKIE)
    return morsel.value if morsel else ''


def cookie_header(token='',remember=False,clear=False):
    if clear:return f'{SESSION_COOKIE}=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict'
    if not re.fullmatch('[a-zA-Z0-9_-]{40,200}',token):raise ValueError('Ungültiger Sessiontoken')
    return f'{SESSION_COOKIE}={token}; Path=/; HttpOnly; SameSite=Strict' + (f'; Max-Age={MAX_DAYS*86400}' if remember else '')


class Sessions:
    def __init__(self,directory:Path):
        self.directory=Path(directory)
        self.directory.mkdir(parents=True,exist_ok=True)
        self.file=self.directory/'auth_sessions.json'
        self.lock=threading.RLock()
        self.active={}
        self.pending={}
        self._read_remembered()

    def _read_remembered(self):
        try:
            content=json.loads(self.file.read_text(encoding='utf-8'))
        except (OSError,ValueError):content={}
        now=_now()
        for key,data in (content.items() if isinstance(content,dict) else []):
            if (re.fullmatch('[a-f0-9]{64}',key) and isinstance(data,dict)
                and isinstance(data.get('until'),(float,int)) and data['until']>now
                and isinstance(data.get('user'),dict)):
                self.active[key]=data

    def _save(self):
        self.directory.mkdir(parents=True,exist_ok=True)
        data={k:v for k,v in self.active.items() if v.get('remember') and v.get('until',0)>_now()}
        temp=self.directory/(self.file.name+'.'+secrets.token_hex(8)+'.tmp')
        try:
            with os.fdopen(os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w',encoding='utf-8') as f:
                json.dump(data,f,ensure_ascii=False);f.flush();os.fsync(f.fileno())
            os.replace(temp,self.file)
            if os.name!='nt':os.chmod(self.file,0o600)
        finally:temp.unlink(missing_ok=True)

    def create(self,user,remember):
        if not isinstance(user,dict) or user.get('provider') not in ('local','google'):
            raise ValueError('Unzulässige Identität')
        token=secrets.token_urlsafe(48)
        ident={'provider':user['provider'], 'id':str(user['id'])[:160], 'name':str(user.get('name','Mitglied'))[:60]}
        with self.lock:
            self.active[_hash(token)]={'user':ident,'remember':bool(remember),'until':_now()+(MAX_DAYS if remember else 1)*86400}
            self._save()
        return token

    def local(self,name,remember=False):
        name=''.join(ch for ch in str(name or '').strip() if ch.isprintable() and ch not in '<>')[:45]
        if not name:raise ValueError('Bitte einen Anzeigenamen eingeben')
        # This is a local alias, not a remotely verified identity.
        return self.create({'provider':'local','id':secrets.token_hex(12),'name':name},remember)

    def get(self,cookie):
        token=_parse_cookie(cookie)
        if not token:return None
        with self.lock:
            item=self.active.get(_hash(token))
            return dict(item['user']) if item and item.get('until',0)>_now() else None

    def logout(self,cookie):
        token=_parse_cookie(cookie)
        if not token:return
        with self.lock:
            if self.active.pop(_hash(token),None):self._save()

    def begin_google(self,client_id,redirect_uri,remember=False):
        if not isinstance(client_id,str) or not client_id.endswith('.apps.googleusercontent.com'):
            raise ValueError('Google-OAuth-Client-ID fehlt oder ist ungültig')
        if not re.fullmatch(r'http://127\.0\.0\.1:\d+/auth/google/callback',redirect_uri):
            raise ValueError('OAuth-Rückruf muss lokaler Loopback sein')
        state=secrets.token_urlsafe(32)
        verifier=secrets.token_urlsafe(64)
        nonce=secrets.token_urlsafe(32)
        challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
        with self.lock:
            self.pending[state]={'verifier':verifier,'nonce':nonce,'redirect_uri':redirect_uri,'at':_now(),'remember':bool(remember)}
            for s,info in list(self.pending.items()):
                if _now()-info['at']>PENDING_SECONDS:self.pending.pop(s,None)
        query={'client_id':client_id,'redirect_uri':redirect_uri,'response_type':'code','scope':'openid profile email',
               'code_challenge':challenge,'code_challenge_method':'S256','state':state,'nonce':nonce,
               'prompt':'select_account'}
        return GOOGLE_AUTHORIZE+'?'+urlencode(query)

    def finish_google(self,client_id,state,code):
        with self.lock:
            attempt=self.pending.pop(state,None)
        if not attempt or _now()-attempt['at']>PENDING_SECONDS:raise ValueError('Anmeldeversuch abgelaufen. Bitte neu starten.')
        if not isinstance(code,str) or len(code)>4096 or not code:raise ValueError('Ungültiger Anmeldecode')
        form=urlencode({'client_id':client_id,'code':code,'code_verifier':attempt['verifier'],
                        'grant_type':'authorization_code','redirect_uri':attempt['redirect_uri'],
                        **({'client_secret':os.getenv('RENDERFARM_GOOGLE_CLIENT_SECRET')} if os.getenv('RENDERFARM_GOOGLE_CLIENT_SECRET') else {})}).encode('utf-8')
        request=Request(GOOGLE_TOKEN,data=form,headers={'Content-Type':'application/x-www-form-urlencoded'},method='POST')
        with urlopen(request,timeout=12) as response:
            reply=json.loads(response.read(100000))
        if not isinstance(reply,dict) or not isinstance(reply.get('id_token'),str):
            raise ValueError('Google lieferte keinen ID-Nachweis')
        try:
            from google.oauth2 import id_token as google_id_token
            from google.auth.transport.requests import Request as AuthRequest
        except ImportError as exc:
            raise ValueError('Für Google-Anmeldung fehlt das optionale Paket google-auth. Siehe LOGIN_SETUP.md.') from exc
        # google-auth verifies Google-issued token signature, issuer, audience and expiry.
        claims=google_id_token.verify_oauth2_token(reply['id_token'],AuthRequest(),client_id)
        if not isinstance(claims,dict) or claims.get('nonce')!=attempt['nonce']:
            raise ValueError('Google-Anmeldung: Nonce stimmt nicht überein')
        if claims.get('iss') not in ('https://accounts.google.com','accounts.google.com'):
            raise ValueError('Google-Anmeldung: Issuer stimmt nicht überein')
        uid=claims.get('sub')
        if not isinstance(uid,str) or not uid:raise ValueError('Google-Anmeldung: Nutzer-ID fehlt')
        # No access/refresh token or password is retained. No email needs to be stored.
        user={'provider':'google','id':uid,'name':claims.get('name') or claims.get('given_name') or 'Google-Konto'}
        token=self.create(user,attempt['remember'])
        return token,attempt['remember']


def google_client_id():return os.getenv('RENDERFARM_GOOGLE_CLIENT_ID','').strip()

def google_available():
    if not google_client_id():return False
    try:
        import google.oauth2.id_token
        import google.auth.transport.requests
        return True
    except ImportError:return False

