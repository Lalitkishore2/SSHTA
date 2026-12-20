#include <cmath>
#include <fstream>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <vector>
#include "ramulator/base/config.h"
#include "ramulator/base/factory.h"
#include "ramulator/frontend/i_frontend.h"
#include "ramulator/memory_system/i_memory_system.h"
using namespace Ramulator;
using namespace std;
struct Event {long long addr,schedule; int type;long long admit=-1,finish=-1,channel=-1,group=-1;};
int main(int argc,char **argv){
 if(argc!=5) return 2;
 const auto cfg=Config::parse_config_file(argv[1]);
 unique_ptr<IFrontEnd> fe(Factory::create_frontend(cfg));
 unique_ptr<IMemorySystem> mem(Factory::create_memory_system(cfg));
 fe->connect_memory_system(mem.get());mem->connect_frontend(fe.get());
 const int tick_ps=lround(mem->get_tCK()*1000.0);
 if(mem->get_tx_bytes()!=32||tick_ps<=0) throw runtime_error("invalid interface");
 const int gap_ps=stoi(argv[3]);
 ifstream stream(argv[2]);
 long long id,a;
 string op;
 vector<Event> events;
 while(stream>>hex>>a>>op>>dec>>id){
   if(a%64!=0||id*2!=(long long)events.size()||(op!="READ"&&op!="WRITE"))throw runtime_error("trace");
   for(int k=0;k<2;k++) events.push_back({a+32*k,id*gap_ps,op=="WRITE"});
 }
 if(events.size()!=200000)throw runtime_error("trace size");
 long long clk=0;
 size_t next=0,done=0;
 while(done<events.size()){
   if(clk>10000000)throw runtime_error("timeout");
   while(next<events.size()&&events[next].schedule<=clk*tick_ps){
     auto &ev=events[next];
     Request req(ev.addr,ev.type,0,[&,i=next](Request& q){
        auto& x=events[i];
        if(x.finish!=-1||x.addr!=q.addr||x.type!=q.type_id)throw runtime_error("callback");
        x.finish=clk;
        x.channel=q.addr_vec.at(0);
        x.group=q.addr_vec.at(1);
        done++;
     });
     req.size_bytes=32;
     if(!mem->send(req))break;
     ev.admit=clk;
     next++;
   }
   clk++;
   mem->tick();
 }
 mem->finalize();mem->update_stats_recursive();
 ofstream stats(string(argv[4])+".yaml");mem->print_stats(stats);
 ofstream out(string(argv[4])+".csv");
 out<<"admit_tick,callback_tick,channel,rank_or_pc\n";
 for(const auto& e:events) out<<e.admit<<","<<e.finish<<","<<e.channel<<","<<e.group<<"\n";
 cout<<tick_ps<<" "<<clk<<" "<<next<<" "<<done<<"\n";
}
