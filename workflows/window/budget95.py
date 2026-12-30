"""Count operator keys for already entered shifts, excluding first Enter.
One Space grants one, B followed by a fresh Y grants min(4, remaining)
only at remaining >= 3. These counts predict action costs, not speed.
"""
from functools import lru_cache
import json

assert __debug__


@lru_cache(None)
def strategies(left):
    if not left:return (('',0),)
    choices=[('S'+s,n+1) for s,n in strategies(left-1)]
    if left>=3:choices.extend(('BY'+s,n+2) for s,n in strategies(max(0,left-4)))
    return tuple(choices)


def counts(n):
    assert 2<=n<=10
    all_actions=strategies(n-1)
    least=min(nkeys for _,nkeys in all_actions)
    greedy='BY'*((n-1)//4)
    rest=(n-1)%4
    greedy+='BY' if rest==3 else 'S'*rest
    assert (greedy,least) in all_actions
    return dict(length=n,spaces=n-1,keys=least,choices=greedy,saved=n-1-least)


if __name__=='__main__':
    print(json.dumps([counts(n) for n in range(2,11)],sort_keys=True))
