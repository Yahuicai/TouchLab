#include "../firmware/OneTap/OneTap.ino"
#include <cassert>
void hold(bool b,int ms){pressedIn=b;while(ms--)loop();}
int main(){
 clockMs=UINT32_MAX-400;
 pressedIn=true; setup(); hold(true,1500);assert(duties.size()==1);
 hold(false,100);hold(true,15);hold(false,70);assert(duties.size()==1);
 hold(true,3000);assert(duties.size()==3);assert(duties[0]==duties[2]&&duties[1]!=duties[0]);
 hold(false,100);hold(true,80);hold(false,120);hold(true,600);assert(duties.size()==5);
 hold(false,110);hold(true,80);hold(false,1200);assert(duties.size()==7);
}
