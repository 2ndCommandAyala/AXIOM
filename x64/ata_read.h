/* Legacy QEMU IDE. Caller supplies a byte type and private 512-byte buffers. */
static byte in(uint16_t port)
{
    byte v;
    __asm__ volatile ("inb %1,%0":"=a"(v):"d"(port));
    return v;
}
static void out(uint16_t port,byte v)
{
    __asm__ volatile ("outb %0,%1"::"a"(v),"d"(port));
}
static int ready(unsigned p,unsigned data)
{
    for(unsigned i=0;i<4000000;++i) {
        unsigned s=in(p+7);
        if (!s || s==255) return 0;
        if (s&128) continue;
        if (s&33) return 0;
        if ((s&8)==data) return 1;
    }
    return 0;
}
static int read_sector(unsigned unit,unsigned sector,int identify,byte *dst)
{
    unsigned p=unit<2 ? 0x1f0 : 0x170;
    out(p+6,(unit&1) ? 0xf0 : 0xe0);
    for(unsigned i=0;i<4;++i) (void)in(p+0x206);
    if (!ready(p,0)) return 0;
    out(p+2,1); out(p+3,sector); out(p+4,0); out(p+5,0);
    out(p+7,identify ? 0xec : 0x20);
    if (!ready(p,8)) return 0;
    unsigned count=256;
    __asm__ volatile ("cld; rep insw":"+D"(dst),"+c"(count):"d"((uint16_t)p):"memory");
    return ready(p,0);
}
