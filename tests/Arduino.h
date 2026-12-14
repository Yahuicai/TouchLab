#include <cstdint>
#include <vector>
constexpr int LOW=0,OUTPUT=1,INPUT_PULLUP=2;
uint32_t clockMs=0;
bool pressedIn=false;
uint32_t millis(){return clockMs;}
int digitalRead(int){return !pressedIn;}
void digitalWrite(int,int){}
void pinMode(int,int){}
bool ledcAttach(int,int,int){return true;}
bool ledcDetach(int){return true;}
std::vector<uint32_t> duties;
bool ledcWrite(int,uint32_t v){duties.push_back(v);return true;}
void delay(int n){clockMs+=n;}
struct {void begin(int){} void println(const char*){}} Serial;
