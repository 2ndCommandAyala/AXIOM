"""Build distinct handoff guests from the pinned shift shell, without editing it."""
from hashlib import sha256
from pathlib import Path

def derive(src, dst, digest, *changes):
    data = Path("x64", src).read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(src)
    text = data.decode()
    for old, new in changes:
        if text.count(old) != 1:
            raise ValueError(old)
        text = text.replace(old, new)
    Path("build", dst).write_text(text)

derive("note66.c", "note103.c", "842c9b12c860a91b542144bac32bcfb085888498364c9c004751705b3e2997af",
       ('#include "edit67.h"', '#include "edit103.h"'))
derive("edit67.h", "edit103.h", "c2e11eb522d2b6272c064b724db39f69f9d37865eb13afa4f271c818865f5dad",
       ('#include "compile68.h"', '#include "compile103.h"'))
derive("compile68.h", "compile103.h", "267c9cb2025af16972b45419c54e8c0034d7b33717649ae3f6b32464139e8e11",
       ('#include "policy70.h"', '#include "policy103.h"'),
       ('SEED 76', 'SEED 103'), ('if (!event) zero(LABEL76,8);','if (!event) zero(LABEL76,12);'))
derive("policy70.h", "policy103.h", "a50ffd8c5a7b3db75edf1e36afbedf6d5866e8c17d6e202342a03d97caae5f72",
       ('#include "mail76.h"', '#include "peer103.h"'))
derive("boot.asm", "boot103.asm", "121ed9472304f07b740d92caeaeb2ef9381c8c244ce946b637944bb2af4a58bd",
       ("build/shift76.bin","build/shift103.bin"), ("build/peer76.bin","build/peer103.bin"))
