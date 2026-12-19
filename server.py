"""本机店主台。仅当店主主动开启时，额外绑定一个私网地址供顾客扫码。"""
import argparse,contextlib,ipaddress,json,mimetypes,os,re,secrets,socket,sqlite3,sys,threading,urllib.parse
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from http.cookies import SimpleCookie
from pathlib import Path
import ledger,reviews,store,subprocess,kitchen_ai,table_trial

BASE=Path(__file__).resolve().parent
WEB=BASE/'web'
DB=BASE/'.runtime'/'store.sqlite'
LAN=None
LOCK=threading.RLock()
TRIAL=table_trial.TimedTable()
AUTO_CLOSE=None
class ShopHTTPServer(ThreadingHTTPServer):
    # Multiple tables can fetch the JS, CSS and eight photographs at once.
    request_queue_size=128
def connect():
    db=sqlite3.connect(DB, timeout=6)
    db.row_factory=sqlite3.Row
    return db
def init():
    DB.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with contextlib.closing(connect()) as db, db:
        db.execute('PRAGMA journal_mode=WAL')
        store.init(db)
        ledger.init(db)
        reviews.init(db)
    DB.chmod(0o600)
def private_ipv4(addr):
    try:
        parsed=ipaddress.IPv4Address(addr)
        return any(parsed in ipaddress.ip_network(n) for n in ('192.168.0.0/16','10.0.0.0/8','172.16.0.0/12'))
    except ValueError:
        return False
def mac_wifi():
    # A VPN can own the default route without being reachable from a customer's phone.
    try:
        ports=subprocess.check_output(['/usr/sbin/networksetup','-listallhardwareports'],text=True,timeout=3,stderr=subprocess.DEVNULL)
        candidates=re.findall(r'(?i)(?:Wi-Fi|AirPort|无线局域网)[^\n]*\n[^\n]*?\b(en\d+)\b',ports)
        if not candidates:candidates=['en0']
        for name in candidates:
            result=subprocess.run(['/usr/sbin/ipconfig','getifaddr',name],text=True,capture_output=True,timeout=3)
            addr=result.stdout.strip()
            if result.returncode==0 and private_ipv4(addr):return addr
    except (OSError,subprocess.SubprocessError):
        pass
    return ''
def ip():
    if sys.platform=='darwin':return mac_wifi()
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            s.connect(('192.0.2.1',80))
            addr=s.getsockname()[0]
        if private_ipv4(addr):return addr
    except OSError:pass
    return ''
def stop_temporary(marker,port):
    with LOCK:
        if marker==AUTO_CLOSE:network(False,port)
def network(enable,port,temporary=False):
    global LAN,AUTO_CLOSE
    with LOCK:
        if enable is not None and not temporary:AUTO_CLOSE=None
        temporary=temporary and (LAN is None or AUTO_CLOSE is not None)
        if enable is True and not LAN:
            addr=ip()
            if not addr:raise ValueError('找不到局域网地址，请先连接可信 Wi-Fi 或个人热点')
            try:LAN=ShopHTTPServer((addr,port),Handler)
            except OSError:raise ValueError('局域网地址不可用，请检查网络或端口')
            threading.Thread(target=LAN.serve_forever,daemon=True).start()
        if temporary and enable is True:
            AUTO_CLOSE=secrets.token_hex(10)
            timer=threading.Timer(table_trial.TTL+5,stop_temporary,args=(AUTO_CLOSE,port))
            timer.daemon=True
            timer.start()
        if enable is False and LAN:
            LAN.shutdown()
            LAN.server_close()
            LAN=None
        return dict(url='http://%s:%d/'%LAN.server_address if LAN else '',local=f'http://127.0.0.1:{port}/')
def run(a,d,dev,admin,port,ua='',via_lan=False):
    if a=='network' and admin:return network(d.get('enable'),port)
    if a=='trial.start':
        if not admin:raise PermissionError
        seat=store.table_number(d.get('seat'),True)
        lan=d.get('lan') is True
        net=network(True if lan else None,port,temporary=lan)
        return TRIAL.start(seat,net['url'] if lan else net['local'],lan)
    if a.startswith('trial.') or (a in ('mine','order') and 'trial' in d):
        result=TRIAL.handle(connect,a,d,dev,admin,ua,via_lan)
        if a=='trial.stop' and AUTO_CLOSE is not None:
            stop_temporary(AUTO_CLOSE,port)
        return result
    if a.startswith('ai.'):return kitchen_ai.handle(connect,a,d,dev,admin)
    with contextlib.closing(connect()) as db,db:
        if a not in ('ledger.voice','ledger.get','ledger.parse','reviews.get','menu','mine','suggest','summary'):
            db.execute('BEGIN IMMEDIATE')
        else:db.execute('BEGIN')
        if a.startswith('ledger.') or a.startswith('reviews.'):
            if not admin:raise PermissionError
            return (ledger if a.startswith('ledger.') else reviews).handle(db,a,d)
        response=store.handle(db,a,d,dev,admin)
        if a=='menu':response['release']='1.5.0'
        return response
class Handler(BaseHTTPRequestHandler):
    server_version='Taoxianju/1.0'
    def log_message(self,*args):pass
    def check(self):
        addr,port=self.server.server_address
        self.admin=addr=='127.0.0.1' and self.client_address[0]=='127.0.0.1'
        self.port=port
        host=self.headers.get('Host','')
        if host!=f'{addr}:{port}' and not(self.admin and host==f'localhost:{port}'):raise PermissionError
        if self.headers.get('Origin',f'http://{host}')!=f'http://{host}':raise PermissionError
        cookies=SimpleCookie()
        try:cookies.load(self.headers.get('Cookie',''))
        except Exception:pass
        cookie=cookies.get('txj_device')
        self.dev=(cookie.value if cookie and re.fullmatch('[0-9a-f]{48}',cookie.value) else secrets.token_hex(24))
    def send(self,body,typ='application/json; charset=utf-8',status=200):
        if not isinstance(body,bytes):body=json.dumps(body,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type',typ)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','SAMEORIGIN')
        self.send_header('Referrer-Policy','same-origin')
        self.send_header('Cache-Control','no-store' if 'json' in typ or 'html' in typ else 'private, max-age=3600' if typ=='image/jpeg' else 'no-cache')
        if getattr(self,'dev',None):self.send_header('Set-Cookie',f'txj_device={self.dev}; Max-Age=15552000; Path=/; HttpOnly; SameSite=Strict')
        self.end_headers()
        try:self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError):pass
    def do_GET(self):
        try:
            self.check()
            parsed=urllib.parse.urlsplit(self.path)
            path=urllib.parse.unquote(parsed.path)
            if path=='/':
                key=urllib.parse.parse_qs(parsed.query).get('trial',[''])[0]
                if key:TRIAL.land(key,self.dev,not self.admin)
            if path in ('/','/owner','/owner/'):
                if path!='/' and not self.admin:raise PermissionError
                path='/index.html'
            photo=re.fullmatch(r'/dish-photo/([a-f0-9]{24})\.jpg',path)
            if photo:
                with contextlib.closing(connect()) as db:
                    row=db.execute('SELECT jpeg FROM dish_photos WHERE token=?',(photo.group(1),)).fetchone()
                if not row:raise FileNotFoundError
                return self.send(row[0],'image/jpeg')
            file=(WEB/path.lstrip('/')).resolve()
            if WEB not in file.parents or not file.is_file() or any(v.startswith('.') for v in file.relative_to(WEB).parts):raise FileNotFoundError
            if not self.admin and file.relative_to(WEB).as_posix() not in ('index.html','main.js','style.css','icon.svg') and WEB/'assets' not in file.parents:raise PermissionError
            self.send(file.read_bytes(),mimetypes.guess_type(str(file))[0] or 'application/octet-stream')
        except PermissionError:self.send({'error':'本机店主专用'},status=403)
        except (ValueError,OSError):self.send({'error':'文件不存在'},status=404)
    def do_POST(self):
        try:
            self.check()
            if self.path!='/api' or self.headers.get('X-TXJ')!='1' or self.headers.get_content_type()!='application/json':raise PermissionError
            size=int(self.headers.get('Content-Length',0))
            if not 0<size<=1000000:raise ValueError('请求过长，请缩短录音或分批导入')
            obj=json.loads(self.rfile.read(size))
            if not isinstance(obj,dict) or not isinstance(obj.get('action'),str) or not isinstance(obj.get('data'),dict):raise ValueError('请检查格式')
            self.send(run(obj['action'],obj['data'],self.dev,self.admin and self.headers.get('X-Owner')=='1',self.port,
                          self.headers.get('User-Agent',''),not self.admin))
        except PermissionError:self.send({'error':'仅限本机店主操作'},status=403)
        except (ValueError,TypeError,KeyError,sqlite3.ProgrammingError) as e:self.send({'error':str(e) if type(e) is ValueError else '请检查输入格式'},status=400)
        except Exception as e:
            print(type(e).__name__,file=sys.stderr)
            self.send({'error':'暂时无法完成，请检查本机服务后重试'},status=500)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--port',type=int,default=18317)
    p.add_argument('--db',type=Path,default=DB)
    args=p.parse_args()
    DB=args.db.resolve()
    os.umask(0o077)
    init()
    with ShopHTTPServer(('127.0.0.1',args.port),Handler) as server:
        print(f'陶仙居  http://127.0.0.1:{args.port}/owner',flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
        finally:network(False,args.port)
