#!/usr/bin/env python3
"""Offline integration test; no credentials, no external inference, no gallery writes.
Requires Linux, Node >=20, flock, Pillow, and free localhost port 11434.
The loopback server simulates Ollama; this does not evaluate artistic quality.
"""
import json, tempfile, subprocess, threading, hashlib, pathlib, os
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from PIL import Image
P=pathlib.Path(__file__).resolve().with_name("artvision_nonstop_pilot.mjs")
mode="ok"; calls=0
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def reply(self,status,obj):
        b=json.dumps(obj).encode()
        self.send_response(status);self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(b)));self.end_headers();self.wfile.write(b)
    def do_GET(self):
        self.reply(200,{"models":[{"name":"qwen3-vl:4b","digest":"synthetic-digest"}]})
    def do_POST(self):
        global calls
        calls+=1
        data=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert len(data["messages"][0]["images"])==1
        if mode=="429": return self.reply(429,{"error":"rate limit"})
        if mode=="503": return self.reply(503,{"error":"offline"})
        if mode=="bad": return self.reply(200,{"message":{"content":"bad json"}})
        self.reply(200,{"message":{"content":json.dumps(dict(emotion=80,composition=90,framing=90,autonomy=90,social=70,verdict="keep",description="synthetic response",subject="test"))}})

def main():
    global mode,calls
    mode="ok";calls=0
    # Binding fails before any worker is started if real Ollama already owns this port.
    server=ThreadingHTTPServer(("127.0.0.1",11434),H)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);inp=root/"images";inp.mkdir();out=root/"state"
            def pic(name,color):
                f=inp/name;Image.new("RGB",(16,16),color).save(f)
                return hashlib.sha256(f.read_bytes()).hexdigest()
            def run(expected=0,*args):
                env={k:v for k,v in os.environ.items() if k in {"PATH","HOME","LANG","LC_ALL","TMPDIR"}}
                env["ARTVISION_MODEL"]="qwen3-vl:4b"
                p=subprocess.run(["node",str(P),str(inp),str(out),*args],capture_output=True,text=True,timeout=10,env=env)
                assert p.returncode==expected,(p.returncode,p.stdout,p.stderr)
                return p
            def state(sha): return next(out.glob("av-pilot-*"))/(sha+".json")
            a=pic("a.jpg","red");b=pic("b.jpg","blue")
            run(0,"--max-new=1")
            assert calls==1 and len(list(out.glob("av-pilot-*/*.json")))==1
            print("PASS batch limit")
            run();assert calls==2;print("PASS resume from checkpoint")
            run();assert calls==2;print("PASS no repeated inference")
            for sha in [a,b]:
                x=json.loads(state(sha).read_text())
                assert x["state"]=="done" and not x["curatedKeep"] and not x["publish_enabled"] and not x["globalComparisonComplete"]
            print("PASS provisional safety flags")
            c=pic("c.jpg","green")
            mode="429";run(1);assert not state(c).exists()
            print("PASS HTTP429 no per-photo penalty")
            mode="503";run(1);assert not state(c).exists()
            print("PASS HTTP503 no per-photo penalty")
            mode="bad";run();x=json.loads(state(c).read_text())
            assert x["state"]=="retry" and x["attempts"]==1
            before=calls;run();assert calls==before
            print("PASS malformed result retry cooldown")
            state(a).write_text("broken");d=pic("d.jpg","white");mode="ok";run(2)
            assert json.loads(state(d).read_text())["state"]=="done" and state(a).read_text()=="broken"
            print("PASS corrupted checkpoint isolated and reported")
            for f,sha in zip(["a.jpg","b.jpg","c.jpg","d.jpg"],[a,b,c,d]):
                assert hashlib.sha256((inp/f).read_bytes()).hexdigest()==sha
            print("PASS input bytes unchanged")
    finally:
        server.shutdown();server.server_close()
if __name__=="__main__":main()
