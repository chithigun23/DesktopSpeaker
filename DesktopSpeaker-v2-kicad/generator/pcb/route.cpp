// Two-layer grid router, 0.05 mm grid, 0/45/90 degree tracks. route in.txt iterations seed > out.txt
// Every job (one net, or one ground pad looking for a via) is routed over the others at a price, and the price of
// shared copper rises each round until nothing is shared (negotiated congestion). Track width is picked per cell:
// the widest that fits, up to the wanted one.
#include <bits/stdc++.h>
#include <chrono>
#include <thread>
#include <mutex>
#include <condition_variable>
#include <atomic>
using namespace std;
typedef vector<array<double,2>> Poly;
static const double G=.05; int NX,NY,NC;
static const int K=5; static const double WD[K]={.15,.2,.3,.5,.8};   // track widths
static const double CLR=.132, VR=.225, VH=.15;                         // clearance, via radius, via hole radius
static const double SQ=1.41421356;
struct Item{int net;int l;Poly p;double extra;};                      // copper or keep-out. l: 1 F, 2 B, 3 both
struct Comp{vector<pair<int,Poly>> p;};                               // pads already joined by areas
struct Job{string name;int net,pr,wmax,wmin,cls;bool plane;double bmul;vector<Comp> c;};
vector<Item> I;vector<Job> J;vector<vector<int16_t>> own[2];vector<int16_t> vown;vector<uint8_t> vbad,nob[4],goal;
vector<vector<uint16_t>> cnt[2],gcn[2];vector<uint16_t> gvc;vector<uint16_t> vcnt,hcnt;vector<vector<uint16_t>> soft;vector<float> hist[2],vhist;vector<uint8_t> fcost[2];vector<int16_t> fnet[2];
inline int id(int x,int y){return y*NX+x;}
bool inside(const Poly&p,double x,double y){bool r=false;for(size_t i=0,j=p.size()-1;i<p.size();j=i++)if((p[i][1]>y)!=(p[j][1]>y)&&x<(p[j][0]-p[i][0])*(y-p[i][1])/(p[j][1]-p[i][1])+p[i][0])r=!r;return r;}
double dist(const Poly&p,double x,double y){if(inside(p,x,y))return 0;double b=1e9;for(size_t i=0,j=p.size()-1;i<p.size();j=i++){double ax=p[j][0],ay=p[j][1],dx=p[i][0]-ax,dy=p[i][1]-ay,L=dx*dx+dy*dy,t=L?max(0.,min(1.,((x-ax)*dx+(y-ay)*dy)/L)):0;b=min(b,hypot(x-ax-t*dx,y-ay-t*dy));}return b;}
template<class F>void area(const Poly&p,double r,F f){double a=1e9,b=1e9,c=-1e9,d=-1e9;for(auto&q:p){a=min(a,q[0]);b=min(b,q[1]);c=max(c,q[0]);d=max(d,q[1]);}
 int x0=max(0,(int)floor((a-r)/G)),x1=min(NX-1,(int)ceil((c+r)/G)),y0=max(0,(int)floor((b-r)/G)),y1=min(NY-1,(int)ceil((d+r)/G));for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){double q=dist(p,x*G,y*G);if(q<=r)f(id(x,y),q);}}
static inline void put(int16_t&o,int net){if(o==-1)o=net;else if(o!=net)o=-2;}
vector<array<int,2>> disc[K][K],dvt[K],dtv[K],dvv,dhh,dsoft;                 // offsets
vector<array<int,2>> mk(double r){vector<array<int,2>> v;int n=ceil(r/G);for(int y=-n;y<=n;y++)for(int x=-n;x<=n;x++)if(hypot(x*G,y*G)<r-1e-6)v.push_back({x,y});return v;}
struct Node{int c;int8_t l,k,d;};                                             // cell, layer, width class, direction
struct Path{vector<Node> n;};
struct Res{vector<Path> p;vector<int> via;bool ok=false;};
vector<Res> R;
template<class V>void stamp(V&v,int c,const vector<array<int,2>>&o,int s){int x=c%NX,y=c/NX;for(auto&d:o){int a=x+d[0],b=y+d[1];if(a>=0&&b>=0&&a<NX&&b<NY)v[id(a,b)]+=s;}}
void mark(int j,int s){for(auto&p:R[j].p)for(auto&n:p.n){for(int k=0;k<K;k++)stamp(cnt[(int)n.l][k],n.c,disc[(int)n.k][k],s);stamp(vcnt,n.c,dtv[(int)n.k],s);if(J[j].plane){for(int k=0;k<K;k++)stamp(gcn[(int)n.l][k],n.c,disc[(int)n.k][k],s);stamp(gvc,n.c,dtv[(int)n.k],s);}if(J[j].cls)stamp(soft[J[j].cls],n.c,dsoft,s);}
 for(int c:R[j].via){for(int l=0;l<2;l++)for(int k=0;k<K;k++)stamp(cnt[l][k],c,dvt[k],s);stamp(vcnt,c,dvv,s);stamp(hcnt,c,dhh,s);if(J[j].plane){for(int l=0;l<2;l++)for(int k=0;k<K;k++)stamp(gcn[l][k],c,dvt[k],s);stamp(gvc,c,dvv,s);}}}
static const int DX[8]={1,1,0,-1,-1,-1,0,1},DY[8]={0,1,1,1,0,-1,-1,-1};
static const double TC=2.5;   // price of a 45 degree corner. Right angles are not allowed, and a square T-join costs 15. smooth.py straightens the result
double pres=.6,WH=1.35;thread_local vector<float> gs[2];thread_local vector<uint32_t> seen[2],cl[2];thread_local vector<int> par[2];thread_local vector<int8_t> pd[2],pk[2];thread_local vector<uint8_t> tgt[2];thread_local uint32_t stampid=0;
void tinit(){if(gs[0].size())return;for(int l=0;l<2;l++){gs[l].assign(NC,0);seen[l].assign(NC,0);cl[l].assign(NC,0);par[l].assign(NC,-1);pd[l].assign(NC,-1);pk[l].assign(NC,0);tgt[l].assign(NC,0);}}
// cost of a step into cell c on layer l for job j; sets the width class. <0: blocked
inline double cell(const Job&j,int l,int c,int&k){
 double best=-1;for(int q=j.wmax;q>=j.wmin;q--){int16_t o=own[l][q][c];if(o!=-1&&o!=j.net)continue;double m=1+.55*(WD[j.wmax]/WD[q]-1);double n=cnt[l][q][c]-(j.plane?gcn[l][q][c]:0);double v=m*(1+hist[l][c])+(n>0?pres*(1+min(n,20.)*.05):0);if(best<0||v<best){best=v;k=q;}if(n==0)break;}
 if(best<0)return-1;if(fnet[l][c]!=-1&&fnet[l][c]!=j.net)best*=1+fcost[l][c];if(l==1){best*=j.bmul;if(j.cls==2&&nob[0][c])return-1;if(j.cls==1&&nob[0][c])best+=4;}
 if(j.cls){int o=j.cls;for(int q=1;q<4;q++)if(q!=o||o==1)best+=.35*min<int>(soft[q][c],3)*(q==o?.5:1);if(nob[1][c])best+=o==2?6:4;}return best;}
inline double viac(const Job&j,int c){int16_t o=vown[c];if((o!=-1&&o!=j.net)||vbad[c]||hcnt[c]>60000)return-1;double v=(j.plane?6:j.cls==1?30:22)*(1+vhist[c])+(vcnt[c]-(j.plane?gvc[c]:0)>0?pres*12:0)+(hcnt[c]?pres*25:0);for(int l=0;l<2;l++)if(fnet[l][c]!=-1&&fnet[l][c]!=j.net)v+=fcost[l][c]*2;return v;}
bool routeJob(int ji){tinit();Job&j=J[ji];Res&r=R[ji];r=Res();int n=j.c.size();vector<vector<array<int,2>>> cells(n);
 for(int i=0;i<n;i++)for(auto&q:j.c[i].p){double best=1e9;int bc=-1;size_t s0=cells[i].size();area(q.second,0,[&](int c,double){double x=(c%NX)*G,y=(c/NX)*G;double in=1e9;for(size_t a=0,b=q.second.size()-1;a<q.second.size();b=a++){double ax=q.second[b][0],ay=q.second[b][1],dx=q.second[a][0]-ax,dy=q.second[a][1]-ay,L=dx*dx+dy*dy,t=L?max(0.,min(1.,((x-ax)*dx+(y-ay)*dy)/L)):0;in=min(in,hypot(x-ax-t*dx,y-ay-t*dy));}
    if(in>=.09)for(int l=0;l<2;l++)if(q.first&(1<<l))cells[i].push_back({c,l});if(-in<best){best=-in;bc=c;}});if(cells[i].size()==s0&&bc>=0)for(int l=0;l<2;l++)if(q.first&(1<<l))cells[i].push_back({bc,l});}
 vector<char> done(n,0);int start=0;if(!j.plane){size_t m=0;for(int i=0;i<n;i++)if(cells[i].size()>m){m=cells[i].size();start=i;}}
 int wx0=NX,wy0=NY,wx1=0,wy1=0;for(auto&v:cells)for(auto&c:v){int x=c[0]%NX,y=c[0]/NX;wx0=min(wx0,x);wx1=max(wx1,x);wy0=min(wy0,y);wy1=max(wy1,y);}{int m=j.plane?120:240;wx0=max(0,wx0-m);wy0=max(0,wy0-m);wx1=min(NX-1,wx1+m);wy1=min(NY-1,wy1+m);}
 vector<array<int,3>> tree;for(auto&c:cells[start])tree.push_back({c[0],c[1],-1});done[start]=1;int left=j.plane?1:n-1;r.ok=true;
 while(left--){ // target: closest component not joined yet
  int tg=-1;double bd=1e18;double tx0=0,ty0=0,tx1=0,ty1=0;
  if(!j.plane){for(int i=0;i<n;i++)if(!done[i]){double d=1e18;size_t st=max<size_t>(1,tree.size()/400),s2=max<size_t>(1,cells[i].size()/40);for(size_t a=0;a<tree.size();a+=st)for(size_t b=0;b<cells[i].size();b+=s2){double x=tree[a][0]%NX-cells[i][b][0]%NX,y=tree[a][0]/NX-cells[i][b][0]/NX;d=min(d,hypot(x,y));}if(d<bd){bd=d;tg=i;}}
   tx0=ty0=1e9;tx1=ty1=-1e9;for(auto&c:cells[tg]){double x=c[0]%NX,y=c[0]/NX;tx0=min(tx0,x);tx1=max(tx1,x);ty0=min(ty0,y);ty1=max(ty1,y);}}
  stampid++;auto H=[&](int c){if(j.plane)return 0.;double x=c%NX,y=c/NX;double dx=max(0.,max(tx0-x,x-tx1)),dy=max(0.,max(ty0-y,y-ty1));return WH*(max(dx,dy)+(SQ-1)*min(dx,dy));};
  typedef tuple<float,int,int8_t> Q;priority_queue<Q,vector<Q>,greater<Q>> q;if(!j.plane)for(auto&c:cells[tg])tgt[c[1]][c[0]]=1;
  for(auto&c:tree){int l=c[1],k;if(cell(j,l,c[0],k)<0)continue;gs[l][c[0]]=0;seen[l][c[0]]=stampid;par[l][c[0]]=-1;pd[l][c[0]]=c[2];pk[l][c[0]]=k;q.push(Q(H(c[0]),c[0],l));}
  int ec=-1,el=0;bool endvia=false;long ex=0;
  float gv=1e18;int gvc=-1,gvl=0;
  while(!q.empty()){auto[f,c,l]=q.top();q.pop();if(cl[(int)l][c]==stampid)continue;cl[(int)l][c]=stampid;ex++;float g0=gs[(int)l][c];if(j.plane){if(gvc>=0&&g0>=gv){ec=gvc;el=gvl;endvia=true;break;}if(goal[c]&&par[(int)l][c]!=-1){ec=c;el=l;break;}double v=viac(j,c);if(v>=0&&!nob[2][c]&&g0+v<gv){gv=g0+v;gvc=c;gvl=l;}}
   else if(tgt[(int)l][c]){ec=c;el=l;break;}
   int x=c%NX,y=c/NX,pdv=pd[(int)l][c];
   for(int d=0;d<8;d++){int t=0;if(pdv>=8)t=((d-pdv)&3)==2?3:0;else if(pdv>=0){t=abs(d-pdv);t=min(t,8-t);if(t>1)continue;}int a=x+DX[d],b=y+DY[d];if(a<wx0||b<wy0||a>wx1||b>wy1)continue;int e=id(a,b);if(cl[(int)l][e]==stampid)continue;int k;double w=cell(j,l,e,k);if(w<0)continue;float g=g0+w*(d&1?SQ:1)+(t==1?TC:t==3?15:0);if(seen[(int)l][e]!=stampid||g<gs[(int)l][e]){seen[(int)l][e]=stampid;gs[(int)l][e]=g;par[(int)l][e]=c;pd[(int)l][e]=d;pk[(int)l][e]=k;q.push(Q(g+H(e),e,l));}}
   if(!j.plane){double v=viac(j,c);int o=1-l;if(v>=0&&cl[o][c]!=stampid){int k;double w=cell(j,o,c,k);if(w>=0){float g=g0+v;if(seen[o][c]!=stampid||g<gs[o][c]){seen[o][c]=stampid;gs[o][c]=g;par[o][c]=-2-c;pd[o][c]=-1;pk[o][c]=k;q.push(Q(g+H(c),c,(int8_t)o));}}}}
  }
  if(ec<0&&gvc>=0){ec=gvc;el=gvl;endvia=true;}
  if(!j.plane)for(auto&c:cells[tg])tgt[c[1]][c[0]]=0;
  if(ec<0){r.ok=false;if(tg>=0)done[tg]=1;continue;}
  if(endvia)r.via.push_back(ec);
  Path p;int c=ec,l=el;while(true){p.n.push_back({c,(int8_t)l,pk[l][c],pd[l][c]});tree.push_back({c,l,pd[l][c]<0?-1:8+(pd[l][c]&3)});int u=par[l][c];if(u==-1)break;if(u<=-2){r.via.push_back(c);r.p.push_back(p);p.n.clear();l=1-l;continue;}c=u;}
  r.p.push_back(p);if(tg>=0){done[tg]=1;for(auto&e:cells[tg])tree.push_back({e[0],e[1],-1});}
 }return r.ok;}
struct Pool{vector<thread> w;mutex m;condition_variable a,b;vector<int> q;size_t nx=0;int busy=0;bool end=false; // keeps its threads, so their big arrays are set up once
 void start(int n){for(int i=0;i<n;i++)w.emplace_back([this]{unique_lock<mutex> k(m);while(true){a.wait(k,[&]{return end||nx<q.size();});if(end)return;int j=q[nx++];busy++;k.unlock();routeJob(j);k.lock();busy--;if(nx>=q.size()&&!busy)b.notify_all();}});}
 void go(const vector<int>&v){unique_lock<mutex> k(m);q=v;nx=0;a.notify_all();b.wait(k,[&]{return nx>=q.size()&&!busy;});}
 ~Pool(){{lock_guard<mutex> k(m);end=true;}a.notify_all();for(auto&t:w)t.join();}}pool;
int conflicts(int j,bool h){int n=0;for(auto&p:R[j].p)for(auto&a:p.n)if(cnt[(int)a.l][(int)a.k][a.c]-(J[j].plane?gcn[(int)a.l][(int)a.k][a.c]:0)>0){n++;if(h)hist[(int)a.l][a.c]+=.4;}for(int c:R[j].via)if(vcnt[c]-(J[j].plane?gvc[c]:0)>0||hcnt[c]){n+=10;if(h)vhist[c]+=.6;}return n;}
int main(int ac,char**av){ifstream f(av[1]);int iters=atoi(av[2]);mt19937 rg(atoi(av[3]));double lim=ac>4?atof(av[4]):50;auto T0=chrono::steady_clock::now();auto el=[&]{return chrono::duration<double>(chrono::steady_clock::now()-T0).count();};
 string t;double W=0,H=0;auto rp=[&](Poly&p){int n;f>>n;p.resize(n);for(auto&q:p)f>>q[0]>>q[1];};
 struct Zn{int l,net,cost;Poly p;};vector<Zn> zn;struct Vb{Poly p;};vector<Poly> smd,holes,gl;vector<double> hr;vector<array<double,3>> hv;struct Nb{int k;Poly p;};vector<Nb> nb;
 while(f>>t){if(t=="B")f>>W>>H;else if(t=="I"){Item i;f>>i.net>>i.l>>i.extra;rp(i.p);I.push_back(i);}else if(t=="Z"){Zn z;f>>z.l>>z.net>>z.cost;rp(z.p);zn.push_back(z);}else if(t=="S"){Poly p;rp(p);smd.push_back(p);}else if(t=="G"){Poly p;rp(p);gl.push_back(p);}
  else if(t=="O"){array<double,3> h;f>>h[0]>>h[1]>>h[2];hv.push_back(h);}else if(t=="N"){Nb n;f>>n.k;rp(n.p);nb.push_back(n);}
  else if(t=="J"){Job j;int n;f>>j.name>>j.net>>j.pr>>j.wmax>>j.wmin>>j.cls>>j.plane>>j.bmul>>n;j.c.resize(n);for(auto&c:j.c){int m;f>>m;c.p.resize(m);for(auto&q:c.p){f>>q.first;rp(q.second);}}J.push_back(j);}}
 NX=round(W/G)+1;NY=round(H/G)+1;NC=NX*NY;
 for(int l=0;l<2;l++){own[l].assign(K,vector<int16_t>(NC,-1));cnt[l].assign(K,vector<uint16_t>(NC,0));gcn[l].assign(K,vector<uint16_t>(NC,0));hist[l].assign(NC,0);fcost[l].assign(NC,0);fnet[l].assign(NC,-1);}
 vown.assign(NC,-1);vbad.assign(NC,0);vcnt.assign(NC,0);gvc.assign(NC,0);hcnt.assign(NC,0);vhist.assign(NC,0);soft.assign(4,vector<uint16_t>(NC,0));for(auto&n:nob)n.assign(NC,0);goal.assign(NC,0);
 for(int a=0;a<K;a++){for(int b=0;b<K;b++)disc[a][b]=mk(WD[a]/2+WD[b]/2+CLR);dvt[a]=mk(VR+WD[a]/2+CLR);dtv[a]=mk(VR+WD[a]/2+CLR);}dvv=mk(2*VR+CLR);dhh=mk(2*VH+.26);dsoft=mk(.75);
 for(auto&i:I){double m=max(WD[K-1]/2,VR)+CLR+i.extra;area(i.p,m,[&](int c,double d){for(int l=0;l<2;l++)if(i.l&(1<<l))for(int k=0;k<K;k++)if(d<WD[k]/2+CLR+i.extra)put(own[l][k][c],i.net);if(d<VR+CLR+i.extra)put(vown[c],i.net);});}
 for(auto&p:smd)area(p,VR+.03,[&](int c,double){vbad[c]=1;});
 for(auto&h:hv){Poly p{{h[0],h[1]},{h[0]+.001,h[1]},{h[0],h[1]+.001}};area(p,h[2]+VH+.26,[&](int c,double){vbad[c]=1;});}
 for(int y=0;y<NY;y++)for(int x=0;x<NX;x++){double e=min(min(x*G,y*G),min(W-x*G,H-y*G));int c=id(x,y);for(int k=0;k<K;k++)if(e<WD[k]/2+.35)for(int l=0;l<2;l++)own[l][k][c]=-2;if(e<VR+.35)vown[c]=-2;}
 for(auto&z:zn)for(int l=0;l<2;l++)if(z.l&(1<<l))area(z.p,0,[&](int c,double){fnet[l][c]=z.net;fcost[l][c]=z.cost;});
 for(auto&n:nb)area(n.p,0,[&](int c,double){nob[n.k][c]=1;});for(auto&p:gl)area(p,0,[&](int c,double){goal[c]=1;});
 int N=J.size();R.resize(N);vector<int> o(N);iota(o.begin(),o.end(),0);stable_sort(o.begin(),o.end(),[&](int a,int b){return J[a].pr<J[b].pr;});
 vector<array<double,4>> bb(N);for(int j=0;j<N;j++){auto&b=bb[j];b={1e9,1e9,-1e9,-1e9};for(auto&c:J[j].c)for(auto&q:c.p)for(auto&p:q.second){b[0]=min(b[0],p[0]-1.5);b[1]=min(b[1],p[1]-1.5);b[2]=max(b[2],p[0]+1.5);b[3]=max(b[3],p[1]+1.5);}}
 double share=.45;int TH=ac>5?atoi(av[5]):6;pool.start(TH); // jobs far apart are routed at the same time
 auto run=[&](vector<int> q,bool keepold){while(q.size()){vector<int> b,rest;for(int j:q){bool ok=(int)b.size()<(keepold?1:TH);if(ok)for(int i:b){double w=min(bb[i][2],bb[j][2])-max(bb[i][0],bb[j][0]),h=min(bb[i][3],bb[j][3])-max(bb[i][1],bb[j][1]);auto ar=[&](int k){return(bb[k][2]-bb[k][0])*(bb[k][3]-bb[k][1]);};if(w>0&&h>0&&w*h>share*min(ar(i),ar(j))){ok=false;break;}}if(ok)b.push_back(j);else rest.push_back(j);}
   vector<Res> old;for(int j:b){mark(j,-1);old.push_back(R[j]);}
   pool.go(b);
   for(size_t i=0;i<b.size();i++){if(keepold&&(!R[b[i]].ok||conflicts(b[i],false)))R[b[i]]=old[i];mark(b[i],1);}q=rest;}};
 int it0=0;if(ac>6){ // go on from an earlier result: names must match
  ifstream w(av[6]);string line;map<string,int> nm;for(int j=0;j<N;j++)nm[J[j].name]=j;int cur=-1;while(getline(w,line)){stringstream s(line);string a;s>>a;if(a=="N"){string b;s>>b;cur=nm.count(b)?nm[b]:-1;if(cur>=0)R[cur].ok=true;}else if(cur>=0&&a=="T"){int l,n;s>>l>>n;Path p;for(int i=0;i<n;i++){int x,y,k;s>>x>>y>>k;p.n.push_back({id(x,y),(int8_t)l,(int8_t)k,0});}R[cur].p.push_back(p);}else if(cur>=0&&a=="V"){int x,y;s>>x>>y;R[cur].via.push_back(id(x,y));}}
  // drop what now touches fixed copper
  vector<int> miss;for(int j=0;j<N;j++){bool bad=!R[j].ok;for(auto&p:R[j].p)for(auto&n:p.n){int16_t q=own[(int)n.l][(int)n.k][n.c];if(q!=-1&&q!=J[j].net)bad=true;}for(int c:R[j].via)if((vown[c]!=-1&&vown[c]!=J[j].net)||vbad[c])bad=true;if(bad){R[j]=Res();miss.push_back(j);}else mark(j,1);}
  {ifstream h(string(av[6])+".hist",ios::binary);if(h){for(int l=0;l<2;l++)h.read((char*)hist[l].data(),NC*4);h.read((char*)vhist.data(),NC*4);h.read((char*)&it0,4);it0=max(0,it0-3);}}fprintf(stderr,"warm start, %d jobs new\n",(int)miss.size());pres=min(80.,.6*pow(1.22,it0));share=0;run(miss,false);}
 else run(o,false);int bestc=INT_MAX,last=it0;vector<Res> best;double t1=el();
 for(int it=1;it<=iters&&el()<lim;it++){pres=min(80.,.6*pow(1.22,it+it0));last=it+it0;vector<int> bad;int tot=0,fail=0;for(int j:o){mark(j,-1);int n=conflicts(j,true);mark(j,1);if(!R[j].ok)fail++;if(n||!R[j].ok)bad.push_back(j);tot+=n;}
  if(it>6)share=0;int sc=tot+fail*1000+(int)bad.size()*150;if(sc<bestc){bestc=sc;best=R;}if(it%5==1||bad.empty())fprintf(stderr,"%d t%.0f conflicts %d jobs %d unrouted %d\n",it,el(),tot,(int)bad.size(),fail);if(bad.empty())break;
  if(it>25||atoi(av[3])>1)shuffle(bad.begin(),bad.end(),rg);run(bad,false);}
 {ofstream h(string(av[1])+".s"+av[3]+".hist",ios::binary);for(int l=0;l<2;l++)h.write((char*)hist[l].data(),NC*4);h.write((char*)vhist.data(),NC*4);h.write((char*)&last,4);}   // prices learned so far, for a warm start
 if(best.size()){for(int j=0;j<N;j++)mark(j,-1);R=best;for(int j=0;j<N;j++)mark(j,1);}
 if(bestc==0){pres=60;WH=1.;for(int rep=0;rep<2&&el()<lim*1.3;rep++)run(o,true);}
 int tot=0;for(int j=0;j<N;j++){mark(j,-1);int n=conflicts(j,false);mark(j,1);if(n||!R[j].ok)printf("X %s %d %d\n",J[j].name.c_str(),n,(int)R[j].ok);tot+=n;}
 fprintf(stderr,"done first %.0fs total %.0fs score %d\n",t1,el(),bestc);
 for(int j=0;j<N;j++){printf("N %s\n",J[j].name.c_str());for(auto&p:R[j].p){printf("T %d %d %d",j,p.n.size()?p.n[0].l:0,(int)p.n.size());for(auto&n:p.n)printf(" %d %d %d",n.c%NX,n.c/NX,n.k);puts("");}for(int c:R[j].via)printf("V %d %d %d\n",j,c%NX,c/NX);}}
