/* Low three bits are the newest grant. 1/2: fresh W/G, 3: original,
 * 4: manual, 5/6: continued w/g. Zero is padding, seven is invalid.
 * Only an intent appends. Exact re-encoding ties every completion to
 * its intent and checks the entire prefix and all unused bits. */
static int append99(unsigned code)
{
    unsigned grant=X[UNITS], last=B->history&7;
    if(B->manual) {
        if(code!=4) return 0;
    } else if(code==3) {
        if(X[REQUEST]) return 0;
    } else if(code==1 || code==2) {
        /* The two frozen programs have the same positive rows.
         * No second activation can resume an original-order request. */
        unsigned bound=X[ROW]+X[ROW+1]+2;
        if((grant && !X[REQUEST]) ||
           X[REQUEST]!=(X[ROW+2]>=bound && X[ROW+3]<bound)) return 0;
    } else if((code!=5 && code!=6) || (last|4)!=code) return 0;
    B->history=(B->history<<3)|code;
    return 1;
}
#ifndef REVIEWER83
static int capture99(void)
{
    /* The source of the installed table is separate from the source of
     * a later pending, refused or withdrawn proposal. Cold recovery and
     * explicit resume both start with no continuation credit. */
    unsigned c=B->manual?4:3;
    if(RAM[0x218]) {
        unsigned who=RAM[0x21a];
        if(B->manual || (who!=8 && who!=16)) return 0;
        c=(who==16?1:2)+B->continued;
    }
    B->continued=4;
    return append99(c);
}
#endif
