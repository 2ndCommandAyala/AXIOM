/* Host only. Link with --gc-sections to discard all device paths.
 * stdin: 1012 source bytes then one 656-byte output record. */
#include <stdio.h>
#define EDIT67
#define COMPILE68
#include "note66.c"

int main(void)
{
    byte source[1012],r[656];
    if (fread(source,1,sizeof source,stdin)!=sizeof source ||
        fread(r,1,sizeof r,stdin)!=sizeof r || getchar()!=EOF ||
        word(r)!=409 || !agrees68(source,sizeof source,r)) return 1;
    unsigned count=0;
    for (unsigned i=2;i<411;++i) {
        byte saved=r[i];
        for (unsigned v=0;v<256;++v) {
            if (v==saved) continue;
            r[i]=(byte)v;
            if (agrees68(source,sizeof source,r)) return 2;
            ++count;
        }
        r[i]=saved;
    }
    for (unsigned i=411;i<656;++i) {
        r[i]=1;
        if (agrees68(source,sizeof source,r)) return 3;
        r[i]=0;
    }
    for (unsigned n=0;n<=641;++n) {
        if (n==409) continue;
        r[0]=(byte)n; r[1]=(byte)(n>>8);
        if (agrees68(source,sizeof source,r)) return 4;
    }
    printf("%u substitutions, 245 padding changes and 641 wrong lengths refused\n",count);
    return count==104295?0:5;
}
