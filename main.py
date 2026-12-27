import argparse
from html.parser import HTMLParser
from urllib.request import Request,urlopen
from urllib.parse import urlparse
from provider import chat

class Extractor(HTMLParser):
    def __init__(self): super().__init__(); self.parts=[]; self.skip=0
    def handle_starttag(self,t,a):
        if t in {"script","style","nav","footer","header","noscript"}: self.skip+=1
    def handle_endtag(self,t):
        if t in {"script","style","nav","footer","header","noscript"} and self.skip: self.skip-=1
    def handle_data(self,d):
        if not self.skip and d.strip(): self.parts.append(d.strip())

def fetch(url):
    u=urlparse(url)
    if u.scheme not in {"http","https"} or not u.netloc: raise ValueError("Expected a valid http(s) URL")
    req=Request(url,headers={"User-Agent":"OpenResearchAssistant/1.0"})
    with urlopen(req,timeout=25) as r: raw=r.read(2_000_000); charset=r.headers.get_content_charset() or "utf-8"
    x=Extractor(); x.feed(raw.decode(charset,errors="replace")); return " ".join(x.parts)[:12000]

def main():
    p=argparse.ArgumentParser(); p.add_argument("urls",nargs="+"); p.add_argument("--question",default="Summarize key findings, evidence, disagreements and open questions."); a=p.parse_args()
    docs=[]
    for url in a.urls:
        try:
            body=fetch(url); docs.append((url,body)); print("Fetched",url,"—",len(body),"characters")
        except Exception as e: print("Fetch failed:",url,e)
    if not docs: raise SystemExit("No URLs could be fetched.")
    context="\n\n".join(f"SOURCE {i}: {u}\n{t}" for i,(u,t) in enumerate(docs,1))
    prompt=f"Question: {a.question}\nUse only the source text. Cite claims with source numbers and URLs. Flag missing or conflicting evidence.\n\n{context}"
    try:
        print("\n=== RESEARCH BRIEF ===\n"+chat([{"role":"user","content":prompt}],"You are a rigorous research analyst. Never fabricate citations."))
        print("\nSources:\n"+"\n".join(f"[{i}] {u}" for i,(u,_) in enumerate(docs,1)))
    except RuntimeError as e: raise SystemExit(str(e))
if __name__=="__main__": main()
