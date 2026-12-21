"""Local chat UI. Python 3.10+ standard library only."""
import atexit
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
import urllib.request as req
from urllib.error import HTTPError
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODEL = "qwen2.5:0.5b"
API = "http://127.0.0.1:11434"
PORT = 8503
HOME = f"http://127.0.0.1:{PORT}"
ROOT = Path(__file__).resolve().parent
OPTIONS = {"num_gpu": 0, "num_ctx": 4096, "num_predict": 512, "temperature": 0.5}
SYSTEM = "你是一个友好的本地中文助手，使用千问 Qwen2.5 0.5B 模型。默认用简体中文清楚简短地回答。不知道时说明不确定。"
opener = req.build_opener(req.ProxyHandler({}))
lock = threading.Lock()

def request(path, data=None, timeout=180):
    payload = None if data is None else json.dumps(data).encode()
    r = req.Request(API + path, data=payload, headers={"Content-Type":"application/json"})
    try:
        return opener.open(r, timeout=timeout)
    except HTTPError as e:
        try:
            detail = json.load(e)["error"]
        except Exception:
            detail = str(e)
        raise RuntimeError("Ollama 返回错误：" + str(detail)) from e
    except TimeoutError as e:
        raise RuntimeError("本地推理超时，请检查内存或稍后重试。") from e
    except OSError as e:
        raise RuntimeError("无法连接本机 Ollama。请打开 Ollama，再重新运行 start.bat。") from e

def read(path, data=None, timeout=180):
    with request(path, data, timeout) as resp:
        return json.load(resp)

def find_model(data):
    return next((m for m in data.get("models", []) if MODEL in (m.get("name"),m.get("model"))), None)

def stop_owned_server(proc):
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def ensure_ollama(allow_download=True):
    env = dict(os.environ, OLLAMA_HOST="127.0.0.1:11434")
    exe = shutil.which("ollama")
    if not exe:
        alt = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Ollama/ollama.exe"
        if alt.is_file():
            exe = str(alt)
    try:
        tags = read("/api/tags", timeout=3)
    except RuntimeError:
        if not exe:
            raise RuntimeError("请先安装并打开 Ollama：https://ollama.com/download")
        print("启动本机 Ollama 服务……")
        proc = subprocess.Popen([exe, "serve"], env=env)
        atexit.register(stop_owned_server,proc)
        for _ in range(30):
            time.sleep(0.5)
            try:
                tags = read("/api/tags", timeout=2)
                break
            except RuntimeError:
                if proc.poll() is not None:
                    break
        else:
            raise RuntimeError("启动超时，请从开始菜单打开 Ollama 后重试。")
        if proc.poll() is not None:
            tags = read("/api/tags", timeout=3)
    if find_model(tags) is None:
        if not allow_download:
            raise RuntimeError("本机未安装千问模型，请先运行 python run.py setup。")
        print("首次使用，正在下载千问 0.5B 模型，约 398 MB……",flush=True)
        if not exe:
            read("/api/pull",{"model":MODEL,"stream":False},timeout=1800)
        elif subprocess.call([exe,"pull",MODEL],env=env):
            raise RuntimeError("请在 PowerShell 执行 ollama pull qwen2.5:0.5b 后重试。")

def check_cpu():
    info = find_model(read("/api/ps",timeout=6))
    if info is None or info.get("size_vram") != 0:
        raise RuntimeError("未确认模型完全使用 CPU，已暂停。请执行 ollama stop qwen2.5:0.5b，再点重试。")

def preload():
    if find_model(read("/api/tags",timeout=5)) is None:
        raise RuntimeError("请在终端运行 ollama pull qwen2.5:0.5b 后重试。")
    read("/api/chat", {"model":MODEL,"messages":[],"options":OPTIONS,"stream":False,"keep_alive":"15m"})
    check_cpu()

def history(messages):
    if not isinstance(messages,list) or not messages or len(messages)%2==0:
        raise ValueError("请先输入问题。")
    keep, budget = [], 1800
    for i in range(len(messages)-1,-1,-1):
        m = messages[i]
        if not isinstance(m,dict) or m.get("role")!=("assistant" if i%2 else "user"):
            raise ValueError("消息顺序错误，请新建对话。")
        s=m.get("content")
        if not isinstance(s,str) or not s.strip():
            raise ValueError("消息不能为空。")
        if not keep and len(s)>1200:
            raise ValueError("每条问题最多 1200 字。")
        if len(s)>budget or len(keep)>=9:
            break
        keep.insert(0,{"role":m["role"],"content":s})
        budget-=len(s)
    if keep[0]["role"]=="assistant":
        keep.pop(0)
    return [{"role":"system","content":SYSTEM}]+keep

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def headers_for(self,kind):
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()

    def do_GET(self):
        if self.path!="/" or self.headers.get("Host") not in (f"127.0.0.1:{PORT}", f"localhost:{PORT}"):
            return self.send_error(404)
        self.headers_for("text/html")
        self.wfile.write((ROOT/"index.html").read_bytes())

    def emit(self,**data):
        self.wfile.write((json.dumps(data,ensure_ascii=False)+chr(10)).encode())
        self.wfile.flush()

    def do_POST(self):
        host=self.headers.get("Host")
        if (host not in (f"127.0.0.1:{PORT}", f"localhost:{PORT}") or
            self.headers.get("Origin")!="http://"+host or
            self.headers.get_content_type()!="application/json" or self.path not in ("/chat","/ready")):
            return self.send_error(403)
        n=self.headers.get("Content-Length","")
        if not n.isdigit() or not 0<int(n)<=200000:
            return self.send_error(413)
        raw=self.rfile.read(int(n))
        self.headers_for("application/x-ndjson")
        try:
            if not lock.acquire(blocking=False):
                return self.emit(error="模型正在处理其他请求，请稍后重试。")
            try:
                preload()
                if self.path=="/ready":
                    return self.emit(done=True)
                messages=history(json.loads(raw).get("messages"))
                body={"model":MODEL,"messages":messages,"stream":True,"options":OPTIONS,"keep_alive":"15m"}
                with request("/api/chat",body) as resp:
                    for line in resp:
                        item=json.loads(line)
                        if item.get("error"):
                            raise RuntimeError(item["error"])
                        chunk=item.get("message",{}).get("content","")
                        if chunk:
                            self.emit(text=chunk)
                        if item.get("done"):
                            check_cpu()
                            return self.emit(done=True,limit=item.get("done_reason")=="length")
                    raise RuntimeError("回复中断，请重试。")
            finally:
                lock.release()
        except (BrokenPipeError,ConnectionResetError):
            pass
        except Exception as e:
            self.emit(error=str(e))

def main(open_browser=True):
    try:
        with ThreadingHTTPServer(("127.0.0.1",PORT),Handler) as server:
            ensure_ollama()
            print("正在加载模型并核实 CPU 模式……",flush=True)
            preload()
            print("CPU 模式已确认。访问 "+HOME+" ，按 Ctrl+C 关闭聊天页面服务。",flush=True)
            if open_browser:
                threading.Timer(0.5,webbrowser.open,args=[HOME]).start()
            server.serve_forever()
    except KeyboardInterrupt:
        return
    except OSError as e:
        sys.exit(f"请检查 {PORT} 端口是否被占用或程序是否已启动。{e}")
    except Exception as e:
        sys.exit(str(e))

if __name__=="__main__":
    main(open_browser="--no-browser" not in sys.argv)
