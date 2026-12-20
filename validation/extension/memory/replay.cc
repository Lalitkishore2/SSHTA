// Match the bundled TraceBasedCPU order (tick then offer), tracking responses independently.
#include "memory_system.h"
#include <iostream>
#include <deque>
#include <fstream>
#include <vector>
#include <unordered_map>
#include <stdexcept>
using namespace std;
struct Req {uint64_t addr; bool wr; uint64_t arrival,admit=0,done=0;};
int main(int argc, char** argv){
 if(argc!=5) return 2;
 ifstream in(argv[1]);
 vector<Req> q; uint64_t a,t,spacing=stoull(argv[4]);string op;
 while(in>>hex>>a>>op>>dec>>t){
    if((op!="READ"&&op!="WRITE")||t!=q.size())throw runtime_error("unexpected trace row");
    q.push_back({a,op=="WRITE",1+t*spacing});
 }
 if(q.size()!=100000) throw runtime_error("incomplete trace");
 uint64_t clk=0;size_t next=0,done=0;
 unordered_map<uint64_t,deque<size_t>> pending;
 size_t overlap=0;
 auto callback=[&](uint64_t addr,bool wr){
    auto it=pending.find(2*addr+wr);
    if(it==pending.end()) throw runtime_error("unmatched callback");
    q[it->second.front()].done=clk;
    it->second.pop_front();
    if(it->second.empty()) pending.erase(it);
    done++;
 };
 dramsim3::MemorySystem m(argv[2],argv[3],[&](uint64_t addr){callback(addr,false);},[&](uint64_t addr){callback(addr,true);});
 if (m.GetBusBits()!=128||m.GetBurstLength()!=16||m.GetTCK()!=0.83) throw runtime_error("proxy changed");
 while(done<q.size()){
    if(clk>q.back().arrival+5000000) throw runtime_error("timeout");
    m.ClockTick();
    clk++;
    if(next<q.size()){
      Req& r=q[next];
      if(r.arrival<=clk && m.WillAcceptTransaction(r.addr,r.wr)){
         auto& matches=pending[2*r.addr+r.wr];
         if(!matches.empty()) overlap++;
         matches.push_back(next);
         if(!m.AddTransaction(r.addr,r.wr))throw runtime_error("rejected request");
         r.admit=clk;
         next++;
      }
    }
 }
 if(!pending.empty()||next!=q.size()) throw runtime_error("pending responses");
 m.PrintStats();
 ofstream out(string(argv[3])+"/events.csv");
 out<<"arrival,admission,response\n";
 for(auto& r:q) out<<r.arrival<<","<<r.admit<<","<<r.done<<"\n";
 cout<<"matched "<<done<<" responses by operation/address in "<<clk<<" cycles, "<<overlap<<" overlapping key admissions\n";
}
