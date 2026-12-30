/* Ring 3: one postfix function. No parser or compiler entry point.
 * All branches, including paths not taken, must leave exactly one result.
 * Every call evaluates the same function with a fresh x. */
#include <stdint.h>
enum { LIMIT=640, STACK=96, DEPTH=64, FUEL=500000 };
typedef struct {
    uint16_t length, count;
    uint8_t code[1024], input[2048];
    uint32_t argument;
} Input;
typedef struct {
    uint32_t x;
    uint16_t pc, base;
} Frame;
typedef struct {
    uint8_t out[LIMIT];
    uint16_t jump[LIMIT];
    uint32_t stack[STACK], cells[8];
    Frame frames[DEPTH];
} Work;
_Static_assert(sizeof(Work)<=3072, "reserve at least 1 KiB for native stack");

static int verify(const uint8_t *c, unsigned n, Work *w)
{
    unsigned top=0, depth=0, base=0;
    for (unsigned i=0; i<n; ++i) {
        unsigned op=c[i];
        if (op=='#' || op=='x') {
            if (op=='#' && ++i==n) return 0;
            if (++top>STACK) return 0;
        } else if (op=='?') {
            if (top<=base || depth==DEPTH) return 0;
            w->frames[depth++]=(Frame){0,i,base};
            base=--top;
        } else if (op==':' || op=='!') {
            if (!depth || top!=base+1) return 0;
            Frame *b=&w->frames[depth-1];
            if (c[b->pc]!=(op==':' ? '?' : ':')) return 0;
            w->jump[b->pc]=i+1;
            if (op==':') { b->pc=i; top=base; }
            else { base=b->base; --depth; }
        } else if (op=='+' || op=='-' || op=='*' || op=='=' ||
                   op=='<' || op==';' || op=='s') {
            if (top<base+2) return 0;
            --top;
        } else if (op=='i' || op=='g' || op=='e' || op=='f' || op=='r') {
            if (top<=base) return 0;
        } else return 0;
    }
    return top==1 && !depth;
}

__attribute__((section(".text.entry")))
uint64_t evaluate(const Input *p, Work *w, unsigned phase)
{
    unsigned n=p->length;
    if (!n || n>LIMIT || p->count>2048 || !verify(p->code,n,w)) return 0;
    unsigned top=0, pc=0, x=p->argument, depth=0, base=0, used=0;
    for (unsigned i=0;i<8;i++) w->cells[i]=0;
    for (unsigned fuel=FUEL; fuel; --fuel) {
        if (pc==n) {
            if (top!=base+1) return 0;
            if (!depth) {
                if (phase==5) return (1ULL<<32)|w->stack[0];
                return w->stack[0]==0 ? used : 0;
            }
            Frame b=w->frames[--depth];
            x=b.x; pc=b.pc; base=b.base;
            continue;
        }
        unsigned op=p->code[pc++];
        if (op=='#' || op=='x') {
            if (top==STACK) return 0;
            w->stack[top++]=op=='x' ? x : p->code[pc++];
            continue;
        }
        if (op=='!') continue;
        if (op==':') { pc=w->jump[pc-1]; continue; }
        if (top<=base) return 0;
        unsigned v=w->stack[--top];
        if (op=='?') {
            if (!v) pc=w->jump[pc-1];
            continue;
        }
        if (op=='r') {
            if (depth==DEPTH) return 0;
            w->frames[depth++]=(Frame){x,pc,base};
            base=top; x=v; pc=0;
            continue;
        }
        if (op=='i') v=v<p->count ? p->input[v] : 256;
        else if (op=='e') {
            if (used==LIMIT || v>255) return 0;
            w->out[used++]=v;
        } else if (op=='g') {
            if (v>=8) return 0;
            v=w->cells[v];
        } else if (op=='f') return 0;
        else {
            if (top<=base) return 0;
            unsigned u=w->stack[--top];
            if (op=='+') v=u+v;
            else if (op=='-') v=u-v;
            else if (op=='*') v=u*v;
            else if (op=='=') v=u==v;
            else if (op=='<') v=u<v;
            else if (op=='s') {
                if (u>=8) return 0;
                w->cells[u]=v;
            } else if (op!=';') return 0;
        }
        w->stack[top++]=v;
    }
    return 0;
}
