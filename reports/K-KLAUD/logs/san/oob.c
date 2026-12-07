#include <stdint.h>
int oob(int i){ int a[4]={0}; volatile int k=i; return a[k]; }
int shl(int s){ volatile int x=1; return x << s; }
