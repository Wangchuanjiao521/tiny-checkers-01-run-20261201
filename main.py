import json,os,sys,urllib.request,urllib.error
F="abcdefgh";D=[(1,1),(-1,1),(1,-1),(-1,-1)]
SQ=[((i%4)*2+(i//4)%2,i//4) for i in range(32)]
def idx(f,r):
 return r*4+(f-r%2)//2 if 0<=f<8 and 0<=r<8 and (f+r)%2==0 else -1
NB=[[idx(SQ[i][0]+df,SQ[i][1]+dr) for df,dr in D] for i in range(32)]
NM=[F[f]+str(r+1) for f,r in SQ]
VAL={".":0,"b":1,"B":2,"w":-1,"W":-2}
ADV=[0,3,6,10,15,22,32,0]
TT={};nodes=0;BUDGET=6000
class Stop(Exception):pass
def dirs(v):return range(4) if abs(v)==2 else (0,1) if v>0 else (2,3)
def caps(b,i,path,out):
 v=b[i];s=1 if v>0 else -1
 for d in dirs(v):
  m=NB[i][d]
  if m<0:continue
  l=NB[m][d]
  if l<0 or b[l]!=0 or b[m]==0 or (b[m]>0)==(s>0):continue
  b2=b[:];b2[i]=0;b2[m]=0
  cr=abs(v)==1 and SQ[l][1]==(7 if s>0 else 0)
  b2[l]=2*s if cr else v
  if cr:out.append(path+[l])
  else:
   n=len(out);caps(b2,l,path+[l],out)
   if len(out)==n:out.append(path+[l])
def moves(b,s):
 out=[]
 for i in range(32):
  if b[i] and (b[i]>0)==(s>0):caps(b,i,[i],out)
 if out:return out
 for i in range(32):
  v=b[i]
  if not v or (v>0)!=(s>0):continue
  for d in dirs(v):
   j=NB[i][d]
   if j>=0 and b[j]==0:out.append([i,j])
 return out
def iscap(m):return abs(SQ[m[1]][1]-SQ[m[0]][1])==2
def apply(b,m):
 b=b[:];v=b[m[0]];b[m[0]]=0
 for a,c in zip(m,m[1:]):
  if abs(SQ[c][1]-SQ[a][1])==2:b[idx((SQ[a][0]+SQ[c][0])//2,(SQ[a][1]+SQ[c][1])//2)]=0
 if abs(v)==1 and SQ[m[-1]][1]==(7 if v>0 else 0):v=2*(1 if v>0 else -1)
 b[m[-1]]=v;return b
def ev(b,s):
 sc=0
 for i,v in enumerate(b):
  if not v:continue
  f,r=SQ[i];cen=2<=f<=5 and 3<=r<=4
  if abs(v)==2:val=300+(6 if cen else 0)
  else:
   p=r if v>0 else 7-r;val=100+ADV[p]+(4 if p==0 else 0)+(4 if cen else 0)
  sc+=val if v>0 else -val
 return sc*s
def order(b,ms,tm):
 def k(m):
  v=0
  for a,c in zip(m,m[1:]):
   if abs(SQ[c][1]-SQ[a][1])==2:
    x=b[idx((SQ[a][0]+SQ[c][0])//2,(SQ[a][1]+SQ[c][1])//2)];v+=300 if abs(x)==2 else 100
  if abs(b[m[0]])==1 and SQ[m[-1]][1] in(0,7):v+=40
  return -v
 ms.sort(key=k)
 if tm in ms:ms.remove(tm);ms.insert(0,tm)
 return ms
def search(b,s,depth,alpha,beta,ply,nc,plies):
 global nodes;nodes+=1
 if nodes>BUDGET:raise Stop
 if nc>=40:return 0
 ms=moves(b,s)
 if not ms:return -100000+ply
 if plies>=400:return 0
 if depth<=0 and not iscap(ms[0]):return ev(b,s)
 key=(tuple(b),s);e=TT.get(key);tm=None
 if e and depth>0:
  if e[0]>=depth:
   if e[2]==0:return e[1]
   if e[2]==1:alpha=max(alpha,e[1])
   else:beta=min(beta,e[1])
   if alpha>=beta:return e[1]
  tm=e[3]
 a0=alpha;best=-10**9;bm=ms[0]
 for m in order(b,ms,tm):
  v=-search(apply(b,m),-s,depth-1,-beta,-alpha,ply+1,0 if iscap(m) else nc+1,plies+1)
  if v>best:best=v;bm=m
  if v>alpha:alpha=v
  if alpha>=beta:break
 if depth>0:TT[key]=(depth,best,0 if a0<best<beta else 1 if best>=beta else 2,bm)
 return best
def choose(b,s,nc,plies):
 global nodes
 ms=moves(b,s)
 if len(ms)==1:return ms[0]
 best=ms[0]
 for depth in range(1,24):
  nodes=0;cur=best;alpha=-10**9;bv=-10**9
  try:
   for m in order(b,ms[:],best):
    v=-search(apply(b,m),-s,depth-1,-10**9,-alpha,1,0 if iscap(m) else nc+1,plies+1)
    if v>bv:bv=v;cur=m
    if v>alpha:alpha=v
  except Stop:break
  best=cur
  if bv>99000:break
 return best
def post(url,path,body):
 q=urllib.request.Request(url+path,data=json.dumps(body).encode(),headers={"content-type":"application/json"})
 try:
  with urllib.request.urlopen(q) as r:return json.load(r)
 except urllib.error.HTTPError as e:sys.exit(f"{path}: HTTP {e.code}")
def main():
 url=os.environ.get("MAKEFUN_ENV_URL") or sys.exit("MAKEFUN_ENV_URL is not set")
 while True:
  g=post(url,"/game",{})
  if g["status"]=="done":break
  while g["status"]=="your_move":
   p=g["position"].split();b=[VAL[c] for c in p[0]];s=1 if p[1]=="b" else -1
   m=choose(b,s,int(p[2]),g.get("plies",0));mv="".join(NM[i] for i in m)
   if mv not in g["legal_moves"]:mv=g["legal_moves"][0]
   g=post(url,"/move",{"game":g["game"],"move":mv})
if __name__=="__main__":main()
