"""Adapt archived file order to controller order by the actual role marker."""
from record88 import files as volumes


def files(*args,**kw):
    raw,state=volumes(*args,**kw)
    by_id={v[:20].decode():v for v in raw}
    order=tuple('AXIOM83-'+r+'-0000001' for r in ('BASE','DESK','KEEP','COPY'))
    assert len(raw)==len(by_id)==4 and set(by_id)==set(order)
    # The launcher's file i attaches to bus i%2, unit i//2.
    slots=tuple(by_id[serial] for serial in order)
    assert all(slots[2*(i%2)+i//2]==volume for i,volume in enumerate(raw))
    return slots,state
