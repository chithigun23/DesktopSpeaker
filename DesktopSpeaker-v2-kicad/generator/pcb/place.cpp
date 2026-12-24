// Placement optimiser (simulated annealing). place in.txt seed seconds > out.txt
// Keeps courtyards apart, holds each part inside its box, pulls NEAR pads together and keeps nets short.
#include <bits/stdc++.h>
#include <chrono>
using namespace std;
struct Pad{double x,y;int net;}; struct Part{string r;double b[4];vector<Pad>p;double x,y;int a;bool fix;double R[4];double g;vector<int>nets,nr;};
struct Near{int a,b;int pa,pb;double w;};
vector<Part>P;vector<Near>N;vector<vector<pair<int,int>>>net;vector<double>nw;vector<array<double,4>>keep;double W,H;
static const int C[4]={1,0,-1,0},S[4]={0,1,0,-1};
inline void pt(const Part&q,double u,double v,double&x,double&y){x=q.x+u*C[q.a]+v*S[q.a];y=q.y-u*S[q.a]+v*C[q.a];}
inline void bx(const Part&q,double*o){double x0,y0,x1,y1;pt(q,q.b[0],q.b[1],x0,y0);pt(q,q.b[2],q.b[3],x1,y1);o[0]=min(x0,x1);o[1]=min(y0,y1);o[2]=max(x0,x1);o[3]=max(y0,y1);}
double ov(const double*a,const double*b,double g){double dx=min(a[2],b[2])-max(a[0],b[0])+g,dy=min(a[3],b[3])-max(a[1],b[1])+g;return dx>0&&dy>0?min(dx,dy)*2+dx*dy*.3+.3:0;}
double nearc(const Near&n){double x,y,u,v;pt(P[n.a],P[n.a].p[n.pa].x,P[n.a].p[n.pa].y,x,y);pt(P[n.b],P[n.b].p[n.pb].x,P[n.b].p[n.pb].y,u,v);double d=hypot(x-u,y-v);return n.w*(d+max(0.,d-3)*1.0);}
double mst(int k){auto&v=net[k];int n=v.size();if(n<2)return 0;static double X[64],Y[64],D[64];n=min(n,64);for(int i=0;i<n;i++)pt(P[v[i].first],P[v[i].first].p[v[i].second].x,P[v[i].first].p[v[i].second].y,X[i],Y[i]);
 double t=0;for(int i=1;i<n;i++)D[i]=1e9;int c=0;D[0]=-1;for(int s=1;s<n;s++){int b=-1;for(int i=0;i<n;i++)if(D[i]>=0){double dx=fabs(X[i]-X[c]),dy=fabs(Y[i]-Y[c]);D[i]=min(D[i],max(dx,dy)+.414*min(dx,dy));if(b<0||D[i]<D[b])b=i;}t+=D[b];D[b]=-1;c=b;}return t*nw[k];}
vector<array<double,4>>B;
double hard(int i,const double*b){double c=0;const Part&q=P[i];for(size_t j=0;j<P.size();j++)if((int)j!=i)c+=ov(b,B[j].data(),max(q.g,P[j].g));for(auto&k:keep)c+=ov(b,k.data(),0);
 const double*R=q.R;c+=2*(max(0.,R[0]-b[0])+max(0.,R[1]-b[1])+max(0.,b[2]-R[2])+max(0.,b[3]-R[3]));return c;}
double soft(int i){double c=0;for(int k:P[i].nets)c+=mst(k);for(int k:P[i].nr)c+=nearc(N[k]);return c;}
int main(int ac,char**av){ifstream f(av[1]);mt19937_64 g(atoi(av[2]));double secs=atof(av[3]);string t;map<string,int>id;int nn=0;
 while(f>>t){if(t=="B")f>>W>>H;else if(t=="K"){array<double,4>k;f>>k[0]>>k[1]>>k[2]>>k[3];keep.push_back(k);}else if(t=="W"){int k;double w;f>>k>>w;if((int)nw.size()<=k)nw.resize(k+1,0);nw[k]=w;}
  else if(t=="P"){Part q;int n;f>>q.r>>q.fix>>q.x>>q.y>>q.a>>q.g;for(double&v:q.b)f>>v;for(double&v:q.R)f>>v;f>>n;q.p.resize(n);for(auto&p:q.p)f>>p.x>>p.y>>p.net;id[q.r]=P.size();P.push_back(q);}
  else if(t=="N"){Near n;f>>n.a>>n.pa>>n.b>>n.pb>>n.w;N.push_back(n);}}
 net.resize(nw.size());for(size_t i=0;i<P.size();i++){set<int>s;for(size_t j=0;j<P[i].p.size();j++){int k=P[i].p[j].net;if(k>=0&&nw[k]>0){net[k].push_back({(int)i,(int)j});s.insert(k);}}P[i].nets.assign(s.begin(),s.end());}
 for(size_t i=0;i<N.size();i++){P[N[i].a].nr.push_back(i);P[N[i].b].nr.push_back(i);}
 vector<int>M;uniform_real_distribution<double>U(0,1);for(size_t i=0;i<P.size();i++)if(!P[i].fix){M.push_back(i);auto&q=P[i];if(q.x<-900){q.x=q.R[0]+U(g)*(q.R[2]-q.R[0]);q.y=q.R[1]+U(g)*(q.R[3]-q.R[1]);}}
 B.resize(P.size());for(size_t i=0;i<P.size();i++)bx(P[i],B[i].data());
 auto t0=chrono::steady_clock::now();double T=30,fr=0;long it=0;double T0=atof(ac>4?av[4]:"40"),T1=.03;const double G=.25;
 while(true){if((it++&1023)==0){fr=chrono::duration<double>(chrono::steady_clock::now()-t0).count()/secs;if(fr>=1)break;T=T0*pow(T1/T0,fr);}
  double hw=4+900*fr*fr;int i=M[g()%M.size()];Part&q=P[i];double r=U(g);
  if(r<.82){double ox=q.x,oy=q.y;int oa=q.a;double before=soft(i)+hw*hard(i,B[i].data());double span=max(.25,25*pow(1-fr,2.2));
   if(r<.18)q.a=(q.a+1+g()%3)&3;else if(r<.22&&N.size()&&q.nr.size()){auto&n=N[q.nr[g()%q.nr.size()]];int o=n.a==i?n.b:n.a;q.x=P[o].x+(U(g)-.5)*10;q.y=P[o].y+(U(g)-.5)*10;}
   else{q.x+=(U(g)-.5)*2*span;q.y+=(U(g)-.5)*2*span;}
   q.x=round(q.x/G)*G;q.y=round(q.y/G)*G;array<double,4>b;bx(q,b.data());double d=soft(i)+hw*hard(i,b.data())-before;if(d<=0||U(g)<exp(-d/T))B[i]=b;else{q.x=ox;q.y=oy;q.a=oa;}}
  else{int j=M[g()%M.size()];if(j==i)continue;Part&s=P[j];double e=soft(i)+soft(j)+hw*(hard(i,B[i].data())+hard(j,B[j].data()));auto bi=B[i],bj=B[j];double a1=q.x,a2=q.y,b1=s.x,b2=s.y;int a3=q.a,b3=s.a;swap(q.x,s.x);swap(q.y,s.y);if(U(g)<.5)swap(q.a,s.a);bx(q,B[i].data());bx(s,B[j].data());
   double d=soft(i)+soft(j)+hw*(hard(i,B[i].data())+hard(j,B[j].data()))-e;if(!(d<=0||U(g)<exp(-d/T))){q.x=a1;q.y=a2;q.a=a3;s.x=b1;s.y=b2;s.a=b3;B[i]=bi;B[j]=bj;}}}
 double h=0,w=0,n=0;vector<string>bad;for(int i:M){double z=hard(i,B[i].data());if(z>0){h+=z;bad.push_back(P[i].r);}}for(size_t k=0;k<net.size();k++)if(nw[k]>0)w+=mst(k);for(auto&q:N)n+=nearc(q);
 printf("S %.1f %.1f %.1f %ld",h,w,n,it);for(auto&b:bad)printf(" %s",b.c_str());puts("");for(auto&q:P)printf("%s %.3f %.3f %d\n",q.r.c_str(),q.x,q.y,q.a*90);}
