"""
Submission Review & Correction Tool — Interactive Canvas BBox Editor
Usage: pip install flask && python review_submission.py
"""
import os, csv, json, webbrowser, threading
from flask import Flask, send_file, jsonify, request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SUBMISSION_CSV = os.path.join(BASE_DIR, "submission.csv")
OUTPUT_CSV = os.path.join(BASE_DIR, "submission_corrected.csv")
TEST_IMG = os.path.join(BASE_DIR, "Dataset", "dal-shemagh-detection-challenge", "images", "test")

def parse_pred(s):
    if not s or s.strip() == "-": return []
    t = s.strip().split(); dets = []; i = 0
    while i + 5 < len(t):
        dets.append(dict(cls=int(t[i]),conf=float(t[i+1]),cx=float(t[i+2]),cy=float(t[i+3]),w=float(t[i+4]),h=float(t[i+5])))
        i += 6
    return dets

def ser_dets(dets):
    if not dets: return "-"
    return " ".join(f"{d['cls']} {d['conf']:.4f} {d['cx']:.4f} {d['cy']:.4f} {d['w']:.4f} {d['h']:.4f}" for d in dets)

def load_sub(path):
    rows = []
    with open(path) as f:
        for r in csv.DictReader(f):
            rows.append(dict(filename=r["filename"], right_place=int(r["right_place"]), dets=parse_pred(r["prediction_string"])))
    return rows

data = load_sub(SUBMISSION_CSV)
app = Flask(__name__)

@app.route("/")
def index(): return HTML

@app.route("/api/count")
def api_count(): return jsonify(count=len(data))

@app.route("/api/data/<int:idx>")
def api_get(idx):
    r = data[idx]
    return jsonify(filename=r["filename"], right_place=r["right_place"], dets=r["dets"], idx=idx, total=len(data))

@app.route("/api/data/<int:idx>", methods=["POST"])
def api_set(idx):
    b = request.json; data[idx]["right_place"] = b["right_place"]; data[idx]["dets"] = b["dets"]
    return jsonify(ok=True)

@app.route("/api/image/<int:idx>")
def api_image(idx): return send_file(os.path.join(TEST_IMG, data[idx]["filename"]))

@app.route("/api/save", methods=["POST"])
def api_save():
    with open(OUTPUT_CSV, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["filename","right_place","prediction_string"])
        for r in data: w.writerow([r["filename"], r["right_place"], ser_dets(r["dets"])])
    return jsonify(ok=True, path=OUTPUT_CSV)

HTML = r"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Submission Review</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:system-ui,Arial;background:#1a1a2e;color:#e0e0e0;display:flex;height:100vh;overflow:hidden}
#left{padding:10px;display:flex;align-items:flex-start;justify-content:center}
canvas{border:2px solid #444;background:#000}
#panel{width:320px;padding:15px;overflow-y:auto;height:100vh;background:#16213e;border-left:1px solid #333}
.sec{margin-bottom:14px}
.sec h3{font-size:13px;color:#7ec8e3;margin-bottom:6px;text-transform:uppercase;letter-spacing:1px}
button{padding:5px 10px;margin:2px;border:none;border-radius:4px;cursor:pointer;font-size:12px;color:#fff}
.bg{background:#2196F3}.br{background:#f44336}.bs{background:#4CAF50}.bw{background:#ff9800}
.bd{background:#555}
button:hover{opacity:0.85}
input[type=number]{width:55px;padding:3px;background:#222;color:#eee;border:1px solid #555;border-radius:3px;font-size:12px}
label{font-size:13px;cursor:pointer}
.cb{margin:4px 0;display:flex;align-items:center;gap:6px}
.cb input{width:16px;height:16px;cursor:pointer}
#info{background:#0f3460;padding:8px;border-radius:4px;font-size:13px;line-height:1.5}
#bbox-list{max-height:220px;overflow-y:auto;margin-top:6px}
.bi{padding:5px 8px;margin:2px 0;border-radius:3px;cursor:pointer;display:flex;justify-content:space-between;align-items:center;font-size:12px}
.bi.head{background:rgba(0,255,0,0.12);border-left:3px solid #0f0}
.bi.shemagh{background:rgba(255,102,0,0.12);border-left:3px solid #f60}
.bi.sel{outline:2px solid #fff;outline-offset:-1px}
.bi .x{background:#f44;border:none;color:#fff;padding:1px 5px;border-radius:2px;cursor:pointer;font-size:11px}
#sel-info{font-size:12px;background:#0a1628;padding:6px;border-radius:3px;min-height:30px}
.mode-tag{padding:3px 8px;border-radius:3px;font-size:12px;font-weight:bold}
.m-sel{background:#2196F3}.m-draw{background:#ff9800;color:#000}
#toast{position:fixed;bottom:15px;left:50%;transform:translateX(-50%);background:#4CAF50;color:#fff;padding:8px 20px;border-radius:4px;display:none;font-size:13px;z-index:99}
.nav-row{display:flex;gap:4px;align-items:center;margin:3px 0}
</style></head><body>
<div id="left"><canvas id="c" width="640" height="640"></canvas></div>
<div id="panel">
 <div class="sec"><div id="info">Loading...</div></div>
 <div class="sec"><h3>Mode</h3><span id="mode" class="mode-tag m-sel">SELECT</span></div>
 <div class="sec"><h3>Labels</h3>
  <div class="cb"><input type="checkbox" id="cb-rp"><label for="cb-rp">Right Place</label></div>
 </div>
 <div class="sec"><h3>Bounding Boxes</h3>
  <button class="bs" onclick="startDraw(0)">+ Head</button>
  <button class="bw" onclick="startDraw(1)">+ Shemagh</button>
  <button class="br" onclick="delSel()">Del Selected</button>
  <button class="bd" onclick="delAll()">Del All</button>
  <div id="bbox-list"></div>
 </div>
 <div class="sec"><h3>Selected Box</h3><div id="sel-info">Click a box to select</div>
  <button class="bd" onclick="togCls()" id="tog-btn" style="display:none">Toggle Class</button>
 </div>
 <div class="sec"><h3>Navigate</h3>
  <div class="nav-row">
   <button class="bg" onclick="nav(-1)">Prev</button>
   <button class="bg" onclick="nav(1)">Next</button>
   <input type="number" id="jmp" value="0" min="0">
   <button class="bg" onclick="jmpTo()">Go</button>
  </div>
  <div class="nav-row" style="margin-top:4px;font-size:11px;color:#888">Arrow keys: Prev/Next | Del: delete box | Esc: cancel</div>
 </div>
 <div class="sec"><h3>Save</h3>
  <button class="bs" onclick="saveAll()" style="padding:8px 20px;font-size:14px">Save Corrected CSV</button>
  <div id="smsg" style="font-size:12px;margin-top:4px"></div>
 </div>
</div>
<div id="toast"></div>
<script>
const cv=document.getElementById('c'),cx=cv.getContext('2d'),W=640,H=640;
let idx=0,tot=0,fn='',rp=0,bbs=[],si=-1,mode='sel',dcls=0,ds=null;
const img=new Image();

function mp(e){const r=cv.getBoundingClientRect();return{x:(e.clientX-r.left)*W/r.width,y:(e.clientY-r.top)*H/r.height}}
function tp(b){const x=(b.cx-b.w/2)*W,y=(b.cy-b.h/2)*H;return{x1:x,y1:y,x2:x+b.w*W,y2:y+b.h*H}}
function tn(x1,y1,x2,y2){if(x1>x2)[x1,x2]=[x2,x1];if(y1>y2)[y1,y2]=[y2,y1];return{cx:(x1+x2)/2/W,cy:(y1+y2)/2/H,w:(x2-x1)/W,h:(y2-y1)/H}}
function cl(v,mn,mx){return Math.max(mn,Math.min(mx,v))}

function gh(p){
 const mx=(p.x1+p.x2)/2,my=(p.y1+p.y2)/2;
 return[{x:p.x1,y:p.y1},{x:mx,y:p.y1},{x:p.x2,y:p.y1},{x:p.x2,y:my},
        {x:p.x2,y:p.y2},{x:mx,y:p.y2},{x:p.x1,y:p.y2},{x:p.x1,y:my}];
}

function draw(){
 cx.clearRect(0,0,W,H);
 if(img.complete&&img.naturalWidth>0)cx.drawImage(img,0,0,W,H);
 bbs.forEach((b,i)=>{
  const p=tp(b),c=b.cls===0?'#00FF00':'#FF6600',s=i===si;
  cx.fillStyle=b.cls===0?(s?'rgba(0,255,0,0.2)':'rgba(0,255,0,0.06)'):(s?'rgba(255,102,0,0.2)':'rgba(255,102,0,0.06)');
  cx.fillRect(p.x1,p.y1,p.x2-p.x1,p.y2-p.y1);
  cx.strokeStyle=c;cx.lineWidth=s?3:2;cx.setLineDash([]);
  cx.strokeRect(p.x1,p.y1,p.x2-p.x1,p.y2-p.y1);
  cx.font='bold 13px system-ui';const lb=(b.cls===0?'head':'shemagh')+' '+b.conf.toFixed(2);
  const tw=cx.measureText(lb).width;
  cx.fillStyle=c;cx.fillRect(p.x1,p.y1-18,tw+8,18);
  cx.fillStyle='#000';cx.fillText(lb,p.x1+4,p.y1-4);
  if(s){gh(p).forEach(h=>{cx.fillStyle='#fff';cx.fillRect(h.x-5,h.y-5,10,10);cx.strokeStyle=c;cx.lineWidth=1.5;cx.strokeRect(h.x-5,h.y-5,10,10)})}
 });
 if(ds&&ds.t==='draw'){
  const x1=Math.min(ds.sx,ds.cx_),y1=Math.min(ds.sy,ds.cy_),x2=Math.max(ds.sx,ds.cx_),y2=Math.max(ds.sy,ds.cy_);
  cx.strokeStyle=dcls===0?'#00FF00':'#FF6600';cx.lineWidth=2;cx.setLineDash([6,4]);
  cx.strokeRect(x1,y1,x2-x1,y2-y1);cx.setLineDash([]);
 }
}

function hh(mx,my){
 if(si<0)return-1;const hs=gh(tp(bbs[si]));
 for(let i=0;i<hs.length;i++)if(Math.abs(mx-hs[i].x)<8&&Math.abs(my-hs[i].y)<8)return i;
 return-1;
}
function hb(mx,my){
 for(let i=bbs.length-1;i>=0;i--){const p=tp(bbs[i]);if(mx>=p.x1&&mx<=p.x2&&my>=p.y1&&my<=p.y2)return i;}
 return-1;
}

cv.addEventListener('mousedown',e=>{
 const{x,y}=mp(e);
 if(mode==='draw'){ds={t:'draw',sx:x,sy:y,cx_:x,cy_:y};return}
 const hi=hh(x,y);
 if(hi>=0){const p=tp(bbs[si]);ds={t:'rsz',hi,x1:p.x1,y1:p.y1,x2:p.x2,y2:p.y2,mx:x,my:y};return}
 const bi=hb(x,y);
 if(bi>=0){si=bi;const p=tp(bbs[bi]);ds={t:'mov',ox:x-p.x1,oy:y-p.y1,bw:p.x2-p.x1,bh:p.y2-p.y1};ubl();usi();draw();return}
 si=-1;ubl();usi();draw();
});

cv.addEventListener('mousemove',e=>{
 if(!ds)return;const{x,y}=mp(e);
 if(ds.t==='draw'){ds.cx_=x;ds.cy_=y;draw();return}
 if(ds.t==='mov'){
  const b=bbs[si];let nx=x-ds.ox,ny=y-ds.oy;
  nx=cl(nx,0,W-ds.bw);ny=cl(ny,0,H-ds.bh);
  const n=tn(nx,ny,nx+ds.bw,ny+ds.bh);b.cx=n.cx;b.cy=n.cy;b.w=n.w;b.h=n.h;draw();return;
 }
 if(ds.t==='rsz'){
  const dx=x-ds.mx,dy=y-ds.my;let{x1,y1,x2,y2}=ds;const h=ds.hi;
  if(h===0){x1+=dx;y1+=dy}else if(h===1){y1+=dy}else if(h===2){x2+=dx;y1+=dy}
  else if(h===3){x2+=dx}else if(h===4){x2+=dx;y2+=dy}else if(h===5){y2+=dy}
  else if(h===6){x1+=dx;y2+=dy}else if(h===7){x1+=dx}
  if(Math.abs(x2-x1)<10||Math.abs(y2-y1)<10)return;
  x1=cl(x1,0,W);y1=cl(y1,0,H);x2=cl(x2,0,W);y2=cl(y2,0,H);
  const b=bbs[si],n=tn(x1,y1,x2,y2);b.cx=n.cx;b.cy=n.cy;b.w=n.w;b.h=n.h;
  ds.mx=x;ds.my=y;ds.x1=x1;ds.y1=y1;ds.x2=x2;ds.y2=y2;draw();
 }
});

cv.addEventListener('mouseup',e=>{
 if(!ds)return;
 if(ds.t==='draw'){
  const{x,y}=mp(e);
  const x1=Math.min(ds.sx,x),y1=Math.min(ds.sy,y),x2=Math.max(ds.sx,x),y2=Math.max(ds.sy,y);
  if(x2-x1>8&&y2-y1>8){const n=tn(x1,y1,x2,y2);bbs.push({cls:dcls,conf:1.0,...n});si=bbs.length-1}
  mode='sel';umode();
 }
 ds=null;ubl();usi();draw();
});

cv.addEventListener('mousemove',e=>{
 if(ds)return;const{x,y}=mp(e);
 if(mode==='draw'){cv.style.cursor='crosshair';return}
 if(hh(x,y)>=0){const hi=hh(x,y);
  const cs=['nw-resize','n-resize','ne-resize','e-resize','se-resize','s-resize','sw-resize','w-resize'];
  cv.style.cursor=cs[hi]||'default';return}
 if(hb(x,y)>=0){cv.style.cursor='move';return}
 cv.style.cursor='default';
});

function ubl(){
 const el=document.getElementById('bbox-list');
 if(!bbs.length){el.innerHTML='<div style="color:#666;padding:4px">No detections</div>';return}
 el.innerHTML=bbs.map((b,i)=>{
  const c=b.cls===0?'head':'shemagh',s=i===si?' sel':'';
  return `<div class="bi ${c}${s}" onclick="ssel(${i})"><span>${c} (${b.conf.toFixed(2)})</span><button class="x" onclick="event.stopPropagation();ddel(${i})">X</button></div>`;
 }).join('');
}

function usi(){
 const el=document.getElementById('sel-info'),btn=document.getElementById('tog-btn');
 if(si<0||si>=bbs.length){el.textContent='Click a box to select';btn.style.display='none';return}
 const b=bbs[si];
 el.innerHTML=`<b style="color:${b.cls===0?'#0f0':'#f60'}">${b.cls===0?'HEAD':'SHEMAGH'}</b> conf=${b.conf.toFixed(3)}<br>cx=${b.cx.toFixed(3)} cy=${b.cy.toFixed(3)} w=${b.w.toFixed(3)} h=${b.h.toFixed(3)}`;
 btn.style.display='inline-block';btn.textContent='Change to '+(b.cls===0?'shemagh':'head');
}

function umode(){
 const el=document.getElementById('mode');
 if(mode==='draw'){el.textContent='DRAW '+(dcls===0?'HEAD':'SHEMAGH');el.className='mode-tag m-draw';cv.style.cursor='crosshair'}
 else{el.textContent='SELECT';el.className='mode-tag m-sel';cv.style.cursor='default'}
}

function startDraw(c){mode='draw';dcls=c;si=-1;umode();ubl();usi();draw()}
function ssel(i){si=i;ubl();usi();draw()}
function ddel(i){bbs.splice(i,1);if(si===i)si=-1;else if(si>i)si--;ubl();usi();draw()}
function delSel(){if(si>=0)ddel(si)}
function delAll(){bbs=[];si=-1;ubl();usi();draw()}
function togCls(){if(si>=0){bbs[si].cls=1-bbs[si].cls;ubl();usi();draw()}}

document.getElementById('cb-rp').addEventListener('change',e=>{rp=e.target.checked?1:0});

async function saveCD(){
 if(tot===0)return;
 rp=document.getElementById('cb-rp').checked?1:0;
 await fetch(`/api/data/${idx}`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({right_place:rp,dets:bbs})});
}

async function load(i){
 await saveCD();
 const r=await(await fetch(`/api/data/${i}`)).json();
 idx=r.idx;tot=r.total;fn=r.filename;rp=r.right_place;bbs=r.dets;si=-1;mode='sel';
 document.getElementById('cb-rp').checked=rp===1;
 document.getElementById('jmp').value=idx;
 document.getElementById('info').innerHTML=`<b>Image ${idx+1}/${tot}</b> &mdash; ${fn}`;
 umode();ubl();usi();
 img.onload=()=>draw();img.src=`/api/image/${idx}?t=${Date.now()}`;
}

async function nav(d){const n=idx+d;if(n>=0&&n<tot)await load(n)}
async function jmpTo(){const v=parseInt(document.getElementById('jmp').value);if(v>=0&&v<tot)await load(v)}

function toast(m){const t=document.getElementById('toast');t.textContent=m;t.style.display='block';setTimeout(()=>t.style.display='none',2500)}

async function saveAll(){
 await saveCD();
 const r=await(await fetch('/api/save',{method:'POST'})).json();
 toast('Saved to '+r.path);
}

document.addEventListener('keydown',e=>{
 const t=document.activeElement.tagName;
 if(t==='INPUT')return;
 if(e.key==='Delete'||e.key==='Backspace'){e.preventDefault();delSel()}
 if(e.key==='Escape'){mode='sel';si=-1;ds=null;umode();ubl();usi();draw()}
 if(e.key==='ArrowLeft'){e.preventDefault();nav(-1)}
 if(e.key==='ArrowRight'){e.preventDefault();nav(1)}
});

load(0);
</script></body></html>"""

if __name__ == "__main__":
    port = 7860
    threading.Timer(1.0, lambda: webbrowser.open(f"http://127.0.0.1:{port}")).start()
    app.run(port=port, debug=False)
