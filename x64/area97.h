/* Additional private state in the existing three supervisor pages.
 * Not part of Book: a recover() call discards Book, not the first seal.
 * Both F9 and F10 wipe all three pages. */
typedef struct { byte second,stamp[56],seal[512]; } Area;
#define A97 ((Area *)0x116d00)
_Static_assert(sizeof(Book)<=0x2d00 && sizeof(Area)<=768,"area layout");

#ifdef SECOND97
static int first97(void)
{
    /* open92 has just rechecked the first reservation. Retain its exact
     * bytes and the deterministic input fields, not a permission bit. */
    if(open92(recover())!=KNOWN83 || !witness92(1)) return 0;
    copy(A97->seal,B->io,512);
    byte *d=A97->stamp;
    copy(d,(const byte *)"AX97NEXT",8);
    d[8]=X[N];
    copy(d+9,X+ROW,5);
    d[14]=X[REQUEST];
    d[15]=B->manual;
    for(unsigned i=0;i<10;i++) copy(d+16+i*3,ITEM(i),3);
    copy(d+46,B->order,10);
    return 1;
}
static int retained97(void)
{
    return A97->second && equal(A97->seal+8,B->label,8) &&
           disk97(4,1,0,B->io) && equal(A97->seal,B->io,512);
}
#else
/* A surviving successor is not evidence that an incomplete predecessor
 * was fresh. Only an already sealed first shift may coexist with it. */
static int unused97(void)
{
    for(unsigned u=0;u<5;u++) for(unsigned i=21;i<=40;i++)
        if(!disk97(u,i,0,B->io) || !blank(B->io)) return 0;
    return 1;
}
#endif
