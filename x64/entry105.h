/* Ordinary entry. Return the launch token only to the pre-dispatch stub.
 * This is not an operating-mode grant. Other returns park the machine. */
static int first105(void)
{
    zero(LABEL76,12);
    for (;;) {
        Log72 h={0};
        Box76 b;
        if (!scan72(&h,1) || !read76(&b,&h))
            return stop68("Incident or mailbox refused. Preserve all drives.");
        inspect104(&h,&b,0);
        unsigned k=key(16);
        if (k==STOP) return stop68("Session ended.");
        if (k!=0x42 && k!=0x3d) continue;
        if (!stable76(&b,&h)) return stop68("Review changed. Reconcile first.");
        unsigned choice=k==0x42?1:2;
        inspect104(&h,&b,choice);
        if (in(0x64)&1) return stop68("Busy keyboard.");
        k=key(17);
        if (k==STOP) return stop68("Session ended.");
        if (k!=Y) continue;
        if (!stable76(&b,&h)) return stop68("Review changed. Reconcile first.");
        if (choice==2) return 105;
        return operate70(0,"Original selected.");
    }
}
