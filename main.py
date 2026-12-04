import json,os,urllib.request as U
R=range;M=100000;NODE_CAP=16000;TT={}
C=(0,1,2,3,3,2,1,0);V=[[0]*120 for _ in R(5)]
for s in R(64):
 r,f=divmod(s,8);q=r*10+f+11
 for v,a in((1,r),(-1,7-r)):V[v+2][q]=(100+a*7+C[f]*2)*v
 V[4][q]=300+4*(C[f]+C[r]);V[0][q]=-V[4][q]
class A(Exception):pass
K=lambda b,s:(bytes(v+2 for v in b),s)
D=lambda p,s:(11,9,-9,-11)if p*p==4 else(11,9)if s>0 else(-9,-11)
def CH(b,q,s,p,path,out):
 n=len(out)
 for o in D(p,s):
  if b[q+o]*s in(-1,-2) and b[q+2*o]==0:
   nb=b[:];nb[q]=nb[q+o]=0;cr=p*p==1 and(q+2*o)//10 in(1,8);nb[q+2*o]=2*s if cr else p
   if cr:out+=[path+(q+2*o,)]
   else:CH(nb,q+2*o,s,p,path+(q+2*o,),out)
 if len(out)==n and len(path)>1:out+=[path]
def gen_moves(b,s):
 cap=[];own=[q for q,v in enumerate(b)if v*s in(1,2)]
 for q in own:CH(b,q,s,b[q],(q,),cap)
 return cap or[(q,q+o)for q in own for o in D(b[q],s)if b[q+o]==0]
is_capture=lambda b,m:abs(m[1]-m[0])>11
def apply_move(b,m):
 nb=b[:];p=nb[m[0]];nb[m[0]]=0
 for a,c in zip(m,m[1:]):
  if abs(c-a)>11:nb[(a+c)//2]=0
 nb[m[-1]]=2*p if p*p==1 and m[-1]//10 in(1,8)else p;return nb
def evaluate(b,s):
 sc=0
 for q,v in enumerate(b):
  if v*v in(1,4):
   t=1 if v>0 else-1;sc+=V[v+2][q]+t*2*sum(b[q+o]==0 for o in D(v,t))
 return sc*s
def OD(ms):
 ms.sort(key=len,reverse=1);return ms
def NM(b,s,d,al,be,hmc):
 global nodes;nodes+=1
 if nodes>NODE_CAP:raise A
 if hmc>=40:return 0
 ms=gen_moves(b,s)
 if not ms:return-M-d
 cap=is_capture(b,ms[0])
 if d<=0 and not cap:return evaluate(b,s)
 key=K(b,s);e=TT.get(key)
 if e and e[0]>=d:return e[1]
 a0=al;best=-M-1;nh=0 if cap else hmc+1
 for m in OD(ms):
  sc=-NM(apply_move(b,m),-s,d-1,-be,-al,nh)
  if sc>best:best=sc
  al=max(al,best)
  if al>=be:break
 if a0<best<be:TT[key]=(d,best)
 return best
move_str=lambda m:"".join(chr(96+x%10)+str(x//10)for x in m)
def parse_move(s):return tuple(ord(s[i+1])*10-480+ord(s[i])-96 for i in R(0,len(s)-1,2))
def choose_move(b,s,allowed=None,seen=None):
 global nodes;TT.clear();ms=gen_moves(b,s)
 if allowed:ms=[m for m in ms if move_str(m)in allowed]or[parse_move(x)for x in allowed]
 if len(ms)<2:return ms[0]if ms else None
 best=ms[0];nodes=0
 try:
  for d in R(1,24):
   rb,rs=best,-M-1
   for m in OD(ms):
    nb=apply_move(b,m);sc=-NM(nb,-s,d-1,-M-1,M+1,0 if is_capture(b,m)else 1)
    if seen and K(nb,-s)in seen:sc+=60 if sc<0 else-60
    if sc>rs:rs,rb=sc,m
   best=rb
 except A:pass
 return best
def W(o):
 yield o
 for v in(o.values()if isinstance(o,dict)else o if isinstance(o,list)else()):yield from W(v)
IM=lambda s:isinstance(s,str)and len(s)>3 and all(x in"abcdefgh"and y in"12345678"for x,y in zip(s[::2],s[1::2]))
FL=lambda st:next((o for o in W(st)if isinstance(o,list)and o and all(IM(x)for x in o)),None)
def CAL(st,legal):
 ss=[o for o in W(st)if isinstance(o,str)and len(o)>31]
 best=None;bs=-9;ls=set(legal or[])
 for s in ss:
  for mp in("oO+*","xXoO"):
   d=dict(zip(mp,(1,2,-1,-2)));cs=[c for c in s if c in d or c in".- "]
   if len(cs)!=64:continue
   for fl in(0,1):
    cand=[9]*120
    for i,c in enumerate(cs):cand[11+i%8+(i//8*10 if fl else 70-i//8*10)]=d.get(c,0)
    for sw in(0,1):
     bb=[v if v==9 else-v for v in cand]if sw else cand
     if legal:
      f=parse_move(legal[0])[0]
      if bb[f]not in(1,2,-1,-2):continue
      sd=1 if bb[f]>0 else-1;mine={move_str(m)for m in gen_moves(bb,sd)};sc=len(mine&ls)-len(mine^ls)
     else:sd,sc=1,0
     if sc>bs:bs=sc;best=(bb,sd)
 return best or(None,1)
def PO(p,pay):
 try:return json.loads(U.urlopen(U.Request(B+p,data=json.dumps(pay).encode(),headers={"Content-Type":"application/json"})).read()or b"{}")
 except:return None
def main():
 global B;B=os.environ.get("MAKEFUN_ENV_URL","").rstrip("/")
 if not B:return
 st=PO("/game",{});seen=set();n=0
 while st is not None:
  legal=FL(st)
  if legal==[]:
   n+=1
   if n>1:break
   st=PO("/game",{});continue
  n=0;b,s=CAL(st,legal)
  if b is None:
   st=PO("/move",{"move":legal[0]})if legal else None;continue
  seen.add(K(b,s));ch=choose_move(b,s,legal,seen)
  if ch is None:break
  st=PO("/move",{"move":move_str(ch)})
if __name__=="__main__":main()
