"""Python 3.10+。Codex 与终端共用入口，不依赖第三方 Python 包。"""
import argparse
import json
import sys
from contextlib import contextmanager
from html import escape
import threading
from time import perf_counter
from urllib.error import HTTPError
from urllib.request import Request
import app
import demo


@contextmanager
def temporary_site():
    """走与浏览器相同的路由。测试时使用临时端口，退出自动释放。"""
    previous = app.PORT
    with app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler) as srv:
        app.PORT = srv.server_port
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            yield "http://127.0.0.1:" + str(app.PORT)
        finally:
            srv.shutdown()
            thread.join()
            app.PORT = previous


def chat(url, data, origin=None):
    request = Request(url + "/chat", data=json.dumps(data).encode(),
                      headers={"Origin":origin or url,"Content-Type":"application/json"})
    started = perf_counter()
    chunks = []
    with app.opener.open(request, timeout=900) as stream:
        for line in stream:
            part = json.loads(line)
            if part.get("error"):
                raise RuntimeError(part["error"])
            chunks.append(part.get("text", ""))
            if part.get("done"):
                text = "".join(chunks).strip()
                if not text:
                    raise RuntimeError("收到空回复。")
                return dict(answer=text,seconds=round(perf_counter()-started,2),
                            limit=part.get("limit",False))
    raise RuntimeError("未收到完整回复。")


def check(url, report):
    with app.opener.open(url,timeout=5) as page:
        if page.read() != (app.ROOT / "index.html").read_bytes():
            raise RuntimeError("网页内容和项目文件不一致。")
    report["checks"].append("本机网页读取")
    try:
        chat(url, {}, origin="https://example.invalid")
    except HTTPError as err:
        if err.code != 403:
            raise
    else:
        raise RuntimeError("外部来源请求未被拒绝。")
    report["checks"].append("拒绝外部来源请求")
    demo.validate(url, report["checks"])


def save(report):
    directory = app.ROOT / "output"
    directory.mkdir(exist_ok=True)
    (directory/"results.json").write_text(
        json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    html = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>本机运行记录</title><style>
body{background:#f3f6fa;color:#142a49;max-width:860px;margin:30px auto;padding:0 20px;
font:16px/1.75 system-ui,sans-serif}article{background:white;border:1px solid #dae3ed;
padding:18px 24px;border-radius:14px;margin:16px 0}h1{font-size:26px}h2{font-size:17px}
small{color:#465f80}img{max-width:180px;border-radius:10px}p{white-space:pre-wrap;overflow-wrap:anywhere}
</style>"""
    html += "<h1>"+escape(demo.TITLE)+" · 运行记录</h1>"
    html += "<small>"+escape(app.MODEL)+" · "+escape(app.API)+"</small>"
    html += "<article><h2>应用自检</h2>" + escape(" / ".join(report["checks"]) or "未完成")+"</article>"
    html += "<article><h2>模型推理</h2><p>"+escape(report["status"])+"</p></article>"
    for row in report["turns"]:
        html += "<article><h2>"+escape(row["label"])+"</h2>"+demo.thumbnail(row)
        html += "<p>"+escape(row["question"])+"</p><p>"+escape(row["answer"])+"</p>"
        html += "<small>CPU · "+str(row["seconds"])+" 秒"+(" · 已达长度上限" if row["limit"] else "")+"</small></article>"
    html += "<p>"+escape(demo.NOTE)+"</p></html>"
    (directory/"report.html").write_text(html,encoding="utf-8")
    print("本次运行报告",directory/"report.html")


def run_demo(require_model,offline):
    report = dict(model=app.MODEL,checks=[],turns=[],inference_complete=False,
                  status="未运行模型。")
    code=0
    try:
        with temporary_site() as url:
            check(url, report)
            print("自检通过", "、".join(report["checks"]),flush=True)
            if not offline:
                try:
                    app.ensure_ollama(allow_download=False)
                except Exception as exc:
                    report["status"]="未运行模型。"+str(exc)
                    code=2 if require_model or not isinstance(exc, RuntimeError) else 0
                else:
                    for row in demo.generate(lambda obj: chat(url, obj)):
                        report["turns"].append(row)
                        print(row["label"], row["question"], "\n", row["answer"], flush=True)
                    report.update(inference_complete=True,status="已收到两次模型回复并核验 CPU 模式。请人工检查回答是否正确。")
    except Exception as exc:
        code=1
        report["status"]="测试未完成。"+str(exc)
    print(report["status"])
    save(report)
    return code


def main():
    parser=argparse.ArgumentParser(description=demo.TITLE)
    parser.add_argument("action",choices=["check","setup","demo","serve"],default="demo",nargs="?")
    parser.add_argument("--models",action="store_true",help="要求真实推理，模型不可用时返回非零退出码")
    parser.add_argument("--no-browser",action="store_true",help="服务启动后不弹出浏览器")
    args=parser.parse_args()
    if args.models and args.action!="demo":
        parser.error("--models 仅与 demo 配合使用")
    if args.action=="setup":
        try:
            app.ensure_ollama()
            print("模型已就绪",app.MODEL)
            return 0
        except Exception as exc:
            print("准备失败",exc,file=sys.stderr)
            return 1
    if args.action=="serve":
        app.main(open_browser=not args.no_browser)
        return 0
    return run_demo(args.models,args.action=="check")


if __name__=="__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
