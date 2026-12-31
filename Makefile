.PHONY: test
build/seed.img: seed.asm guard.inc screen.inc
	mkdir -p build
	nasm -f bin -Werror -w-reloc-abs-word -o $@ $<
test: build/seed.img
	python3 test.py

# Only this explicit laboratory build can write to a marked test floppy B.
build/lab.img: seed.asm guard.inc screen.inc journal.inc
	mkdir -p build
	nasm -DLAB_JOURNAL=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: recovery
recovery: build/lab.img
	python3 recovery.py

build/console.img: seed.asm guard.inc screen.inc journal.inc console.inc
	mkdir -p build
	nasm -DLAB_JOURNAL=1 -DRECOVERY_CONSOLE=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: console
console: build/console.img build/lab.img
	python3 console_test.py

# Separate diagnostic image: never attach a writable drive.
build/x64.img: x64/boot.asm
	mkdir -p build
	nasm -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: x64
x64: build/x64.img
	python3 x64/test.py

build/task.img: x64/boot.asm x64/task.inc
	mkdir -p build
	nasm -DUSER_TASK=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: task
task: build/task.img
	python3 x64/test.py --task

build/timer.img: x64/boot.asm x64/task.inc x64/timer.inc
	mkdir -p build
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: timer
timer: build/timer.img
	python3 x64/test.py --timer

build/mail.img: x64/boot.asm x64/task.inc x64/timer.inc x64/mail.inc x64/sender.inc
	mkdir -p build
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DMAIL_TASK=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: mail
mail: build/mail.img
	python3 x64/test.py --mail

build/rule.img: x64/boot.asm x64/task.inc x64/timer.inc x64/mail.inc x64/rule.inc x64/eval.inc x64/run.inc
	mkdir -p build
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DMAIL_TASK=1 -DRULE_TASK=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: rule
rule: build/rule.img
	python3 x64/test.py --rule

build/review.img: x64/boot.asm x64/task.inc x64/timer.inc x64/mail.inc x64/rule.inc x64/eval.inc x64/run.inc x64/review.inc
	mkdir -p build
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DMAIL_TASK=1 -DRULE_TASK=1 -DREVIEW_TASK=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: review
review: build/review.img
	python3 x64/test.py --review

build/switch.img: x64/boot.asm x64/task.inc x64/timer.inc x64/mail.inc x64/rule.inc x64/eval.inc x64/run.inc x64/review.inc x64/switch.inc
	mkdir -p build
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DMAIL_TASK=1 -DRULE_TASK=1 -DREVIEW_TASK=1 -DSWITCH_TASK=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: switch
switch: build/switch.img
	python3 x64/test.py --switch

# Emulator-only. One dedicated, explicitly marked disposable IDE medium.
build/vault.img: x64/boot.asm x64/task.inc x64/timer.inc x64/mail.inc x64/rule.inc x64/eval.inc x64/run.inc x64/review.inc x64/switch.inc x64/vault.inc
	mkdir -p build
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DMAIL_TASK=1 -DRULE_TASK=1 -DREVIEW_TASK=1 -DSWITCH_TASK=1 -DVAULT_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: vault
vault: build/vault.img
	python3 x64/test.py --vault

# Read-only, no journal, no publication gate.
build/dual.img: x64/boot.asm x64/task.inc x64/timer.inc x64/eval.inc x64/run.inc x64/direct.inc x64/dual.inc
	mkdir -p build
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DMAIL_TASK=1 -DRULE_TASK=1 -DDUAL_TASK=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: dual
dual: build/dual.img
	python3 x64/test.py --dual


build/split.img: x64/boot.asm x64/task.inc x64/timer.inc x64/eval.inc x64/run.inc x64/direct.inc x64/dual.inc x64/split.inc x64/emit.inc
	mkdir -p build
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DMAIL_TASK=1 -DRULE_TASK=1 -DDUAL_TASK=1 -DSPLIT_TASK=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: split
split: build/split.img
	python3 x64/test.py --split

build/branch.img: x64/boot.asm x64/task.inc x64/timer.inc x64/eval.inc x64/run.inc x64/direct.inc x64/dual.inc x64/split.inc x64/emit.inc
	mkdir -p build
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DMAIL_TASK=1 -DRULE_TASK=1 -DDUAL_TASK=1 -DSPLIT_TASK=1 -DBRANCH_TASK=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: branch
branch: build/branch.img
	python3 x64/test.py --branch

build/bind.img: x64/boot.asm x64/task.inc x64/timer.inc x64/eval.inc x64/run.inc x64/direct.inc x64/dual.inc x64/split.inc x64/emit.inc
	mkdir -p build
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DMAIL_TASK=1 -DRULE_TASK=1 -DDUAL_TASK=1 -DSPLIT_TASK=1 -DBRANCH_TASK=1 -DBIND_TASK=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: bind
bind: build/bind.img
	python3 x64/test.py --bind

build/bundle.img: x64/boot.asm x64/task.inc x64/timer.inc x64/eval.inc x64/run.inc x64/direct.inc x64/dual.inc x64/split.inc x64/emit.inc x64/bundle.inc x64/pack.py
	mkdir -p build
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DMAIL_TASK=1 -DRULE_TASK=1 -DDUAL_TASK=1 -DSPLIT_TASK=1 -DBRANCH_TASK=1 -DBIND_TASK=1 -DBUNDLE_TASK=1 -f bin -Werror -w-reloc-abs-word -o $@.raw $<
	python3 x64/pack.py $@.raw $@
.PHONY: bundle
bundle: build/bundle.img build/bind.img
	python3 x64/test.py --bundle

build/generate.img: x64/boot.asm x64/task.inc x64/timer.inc x64/eval.inc x64/run.inc x64/direct.inc x64/dual.inc x64/split.inc x64/emit.inc x64/bundle.inc x64/pack.py x64/generate.inc
	mkdir -p build
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DMAIL_TASK=1 -DRULE_TASK=1 -DDUAL_TASK=1 -DSPLIT_TASK=1 -DBRANCH_TASK=1 -DBIND_TASK=1 -DBUNDLE_TASK=1 -DGENERATE_TASK=1 -f bin -Werror -w-reloc-abs-word -o $@.raw $<
	python3 x64/pack.py $@.raw $@
.PHONY: generate
generate: build/generate.img
	python3 x64/test.py --generate

build/translate.img: x64/boot.asm x64/task.inc x64/timer.inc x64/eval.inc x64/run.inc x64/direct.inc x64/dual.inc x64/split.inc x64/emit.inc x64/bundle.inc x64/pack.py x64/generate.inc x64/translate.inc
	mkdir -p build
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DMAIL_TASK=1 -DRULE_TASK=1 -DDUAL_TASK=1 -DSPLIT_TASK=1 -DBRANCH_TASK=1 -DBIND_TASK=1 -DBUNDLE_TASK=1 -DGENERATE_TASK=1 -DTRANSLATE_TASK=1 -f bin -Werror -w-reloc-abs-word -o $@.raw $<
	python3 x64/pack.py $@.raw $@
.PHONY: translate
translate: build/translate.img
	python3 x64/test.py --translate

build/nested.img: x64/boot.asm x64/task.inc x64/timer.inc x64/eval.inc x64/run.inc x64/direct.inc x64/dual.inc x64/split.inc x64/emit.inc x64/bundle.inc x64/pack.py x64/generate.inc x64/translate.inc x64/nested.inc x64/walk.inc
	mkdir -p build
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DMAIL_TASK=1 -DRULE_TASK=1 -DDUAL_TASK=1 -DSPLIT_TASK=1 -DBRANCH_TASK=1 -DBIND_TASK=1 -DBUNDLE_TASK=1 -DGENERATE_TASK=1 -DTRANSLATE_TASK=1 -DNESTED_TASK=1 -f bin -Werror -w-reloc-abs-word -o $@.raw $<
	python3 x64/pack.py $@.raw $@
.PHONY: nested
nested: build/nested.img
	python3 x64/test.py --nested
	python3 x64/test.py --nested-values
.PHONY: nested-values
nested-values: build/nested.img
	python3 x64/test.py --nested-values

build/reader.img: x64/boot.asm x64/task.inc x64/timer.inc x64/eval.inc x64/run.inc x64/direct.inc x64/dual.inc x64/split.inc x64/emit.inc x64/bundle.inc x64/pack.py x64/generate.inc x64/translate.inc x64/nested.inc x64/walk.inc
	mkdir -p build
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DMAIL_TASK=1 -DRULE_TASK=1 -DDUAL_TASK=1 -DSPLIT_TASK=1 -DBRANCH_TASK=1 -DBIND_TASK=1 -DBUNDLE_TASK=1 -DGENERATE_TASK=1 -DTRANSLATE_TASK=1 -DNESTED_TASK=1 -DREADER_TASK=1 -f bin -Werror -w-reloc-abs-word -o $@.raw $<
	python3 x64/pack.py $@.raw $@
.PHONY: reader
reader: build/reader.img
	python3 x64/test.py --reader
	python3 x64/test.py --reader-shapes
.PHONY: reader-check reader-shapes
reader-check: build/reader.img
	python3 x64/test.py --reader
reader-shapes: build/reader.img
	python3 x64/test.py --reader-shapes

build/cursor.img: x64/boot.asm x64/task.inc x64/timer.inc x64/eval.inc x64/run.inc x64/direct.inc x64/dual.inc x64/split.inc x64/emit.inc x64/bundle.inc x64/pack.py x64/generate.inc x64/translate.inc x64/nested.inc x64/scan.inc x64/cursor.inc
	mkdir -p build
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DMAIL_TASK=1 -DRULE_TASK=1 -DDUAL_TASK=1 -DSPLIT_TASK=1 -DBRANCH_TASK=1 -DBIND_TASK=1 -DBUNDLE_TASK=1 -DGENERATE_TASK=1 -DTRANSLATE_TASK=1 -DNESTED_TASK=1 -DREADER_TASK=1 -DCURSOR_TASK=1 -f bin -Werror -w-reloc-abs-word -o $@.raw $<
	python3 x64/pack.py $@.raw $@
.PHONY: cursor
cursor: build/cursor.img
	python3 x64/test.py --cursor
	python3 x64/test.py --cursor-shapes
.PHONY: cursor-check cursor-shapes
cursor-check: build/cursor.img
	python3 x64/test.py --cursor
cursor-shapes: build/cursor.img
	python3 x64/test.py --cursor-shapes

build/order.img: x64/boot.asm x64/task.inc x64/timer.inc x64/eval.inc x64/run.inc x64/direct.inc x64/dual.inc x64/split.inc x64/emit.inc x64/bundle.inc x64/pack.py x64/generate.inc x64/translate.inc x64/nested.inc x64/scan.inc x64/cursor.inc x64/order.inc
	mkdir -p build
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DMAIL_TASK=1 -DRULE_TASK=1 -DDUAL_TASK=1 -DSPLIT_TASK=1 -DBRANCH_TASK=1 -DBIND_TASK=1 -DBUNDLE_TASK=1 -DGENERATE_TASK=1 -DTRANSLATE_TASK=1 -DNESTED_TASK=1 -DREADER_TASK=1 -DCURSOR_TASK=1 -DORDER_TASK=1 -f bin -Werror -w-reloc-abs-word -o $@.raw $<
	python3 x64/pack.py $@.raw $@
.PHONY: order
order: build/order.img
	python3 x64/test.py --order
	python3 x64/test.py --order-shapes
.PHONY: order-check order-shapes
order-check: build/order.img
	python3 x64/test.py --order
order-shapes: build/order.img
	python3 x64/test.py --order-shapes

build/module-core.raw: x64/boot.asm x64/task.inc x64/timer.inc x64/eval.inc x64/run.inc x64/direct.inc x64/dual.inc x64/split.inc x64/emit.inc x64/bundle.inc x64/pack.py x64/generate.inc x64/translate.inc x64/nested.inc x64/scan.inc x64/cursor.inc x64/order.inc x64/module.inc
	mkdir -p build
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DMAIL_TASK=1 -DRULE_TASK=1 -DDUAL_TASK=1 -DSPLIT_TASK=1 -DBRANCH_TASK=1 -DBIND_TASK=1 -DBUNDLE_TASK=1 -DGENERATE_TASK=1 -DTRANSLATE_TASK=1 -DNESTED_TASK=1 -DREADER_TASK=1 -DCURSOR_TASK=1 -DORDER_TASK=1 -DMODULE_TASK=1 -f bin -Werror -w-reloc-abs-word -o $@ $<

build/module.img: build/module-core.raw x64/source_module.py x64/translator.lisp x64/pack.py
	python3 x64/source_module.py $< x64/translator.lisp $@
.PHONY: module
module: build/module.img
	python3 x64/test.py --module
	python3 x64/test.py --module-shapes
.PHONY: module-check module-shapes
module-check: build/module.img
	python3 x64/test.py --module
module-shapes: build/module.img
	python3 x64/test.py --module-shapes

build/retry-core.raw: x64/boot.asm x64/task.inc x64/timer.inc x64/eval.inc x64/run.inc x64/direct.inc x64/dual.inc x64/split.inc x64/emit.inc x64/bundle.inc x64/pack.py x64/generate.inc x64/translate.inc x64/nested.inc x64/scan.inc x64/cursor.inc x64/order.inc x64/module.inc x64/retry.inc
	mkdir -p build
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DMAIL_TASK=1 -DRULE_TASK=1 -DDUAL_TASK=1 -DSPLIT_TASK=1 -DBRANCH_TASK=1 -DBIND_TASK=1 -DBUNDLE_TASK=1 -DGENERATE_TASK=1 -DTRANSLATE_TASK=1 -DNESTED_TASK=1 -DREADER_TASK=1 -DCURSOR_TASK=1 -DORDER_TASK=1 -DMODULE_TASK=1 -DRETRY_TASK=1 -f bin -Werror -w-reloc-abs-word -o $@ $<

build/retry.img: build/retry-core.raw x64/source_module.py x64/retry_image.py x64/translator.lisp x64/candidate.lisp x64/pack.py
	python3 x64/retry_image.py $< $@
.PHONY: retry
retry: build/retry.img
	python3 x64/test.py --retry
	python3 x64/test.py --retry-shapes
.PHONY: retry-check retry-shapes
retry-check: build/retry.img
	python3 x64/test.py --retry
retry-shapes: build/retry.img
	python3 x64/test.py --retry-shapes

# Hosted trial only: a freestanding decision function and a local SQLite adapter.
build/triage.so: workflows/triage/policy.c
	mkdir -p build
	$(CC) -std=c11 -pedantic -Wall -Wextra -Werror -O2 -fPIC -ffreestanding -fno-builtin -fno-stack-protector -nostdlib -shared -Wl,-z,defs,-z,noexecstack -o $@ $<
.PHONY: triage
triage: build/triage.so
	python3 workflows/triage/benchmark.py
	python3 workflows/triage/test_triage.py
.PHONY: triage-demo
triage-demo: build/triage.so
	python3 workflows/triage/demo.py

.PHONY: backup-trial
backup-trial: build/triage.so
	python3 workflows/triage/backup_trial/verify.py

# One receipt evaluator, hosted and freestanding. Use an x86-64 GNU toolchain.
RECEIPT_SRC = workflows/triage/receipts.c workflows/triage/policy.c
RECEIPT_CFLAGS = -std=c11 -pedantic -Wall -Wextra -Werror -Os -ffreestanding -fno-builtin -fno-stack-protector -nostdlib
build/receipts.so: $(RECEIPT_SRC)
	mkdir -p build
	$(CC) $(RECEIPT_CFLAGS) -fPIC -shared -Wl,-z,defs,-z,noexecstack -o $@ $<
build/receipts.bin: $(RECEIPT_SRC) x64/receipts.ld
	mkdir -p build
	$(CC) $(RECEIPT_CFLAGS) -fpie -fno-asynchronous-unwind-tables -fno-jump-tables -fcf-protection=none -mgeneral-regs-only -mno-red-zone -c -o build/receipts.o $<
	$(LD) --defsym=batch_entry=receipt_batch -T x64/receipts.ld -o build/receipts.elf build/receipts.o
	objcopy -O binary -j .text build/receipts.elf $@
build/receipts.img: x64/boot.asm x64/task.inc x64/timer.inc build/receipts.bin
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DRECEIPT_TASK=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: receipts
receipts: build/receipts.img build/receipts.so
	python3 x64/test.py --receipts

# Two restricted invocations with a bounded checkpoint between them.
RESUME_SRC = workflows/triage/resume.c $(RECEIPT_SRC)
build/resume.so: $(RESUME_SRC)
	mkdir -p build
	$(CC) $(RECEIPT_CFLAGS) -fPIC -shared -Wl,-z,defs,-z,noexecstack -o $@ $<
build/resume.bin: $(RESUME_SRC) x64/resume.ld
	mkdir -p build
	$(CC) $(RECEIPT_CFLAGS) -fpie -fno-asynchronous-unwind-tables -fno-jump-tables -fcf-protection=none -mgeneral-regs-only -mno-red-zone -c -o build/resume.o $<
	$(LD) -T x64/resume.ld -o build/resume.elf build/resume.o
	objcopy -O binary -j .text build/resume.elf $@
build/resume.img: x64/boot.asm x64/task.inc x64/timer.inc x64/resume.inc build/resume.bin
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DRECEIPT_TASK=1 -DRESUME_TASK=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: resume
resume: build/resume.img build/resume.so
	python3 x64/test.py --resume

# Emulator only. Explicit synthetic, serial- and marker-checked ATA lab.
build/cold.img: x64/boot.asm x64/task.inc x64/timer.inc x64/resume.inc x64/vault.inc x64/cold.inc build/resume.bin
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DRECEIPT_TASK=1 -DRESUME_TASK=1 -DVAULT_LAB=1 -DCOLD_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: cold
cold: build/cold.img
	python3 x64/test.py --cold

# One unchanged read-only image. The scoring harness sends observations only.
build/observed.bin: workflows/triage/observed.c workflows/triage/policy.c x64/receipts.ld
	mkdir -p build
	$(CC) $(RECEIPT_CFLAGS) -fpie -fno-asynchronous-unwind-tables -fno-jump-tables -fcf-protection=none -mgeneral-regs-only -mno-red-zone -c -o build/observed.o $<
	$(LD) --defsym=batch_entry=observed_batch -T x64/receipts.ld -o build/observed.elf build/observed.o
	objcopy -O binary -j .text build/observed.elf $@
build/observed.img: x64/boot.asm x64/task.inc x64/timer.inc x64/observed.inc build/observed.bin
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DOBS_TASK=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: observed observed-check
observed: build/observed.img
	python3 x64/test.py --observed
observed-check: build/observed.img
	python3 x64/test.py --observed-check

# Emulator only: externally scored session on its own marked disposable disk.
build/stream.img: x64/boot.asm x64/task.inc x64/timer.inc x64/observed.inc x64/stream.inc x64/vault.inc build/observed.bin
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DOBS_TASK=1 -DVAULT_LAB=1 -DCOLD_LAB=1 -DSTREAM_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: stream stream-check
stream: build/stream.img
	python3 x64/test.py --stream
stream-check: build/stream.img
	python3 x64/test.py --stream-check

# A separate freestanding implementation with no proposer or policy dependency.
build/witness.bin: workflows/triage/witness.c x64/receipts.ld
	mkdir -p build
	$(CC) $(RECEIPT_CFLAGS) -fpie -fno-asynchronous-unwind-tables -fno-jump-tables -fcf-protection=none -mgeneral-regs-only -mno-red-zone -c -o build/witness.o $<
	$(LD) --defsym=batch_entry=witness_batch -T x64/receipts.ld -o build/witness.elf build/witness.o
	objcopy -O binary -j .text build/witness.elf $@
build/witness.img: x64/boot.asm x64/task.inc x64/timer.inc x64/observed.inc x64/stream.inc x64/vault.inc x64/witness.inc build/observed.bin build/witness.bin
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DOBS_TASK=1 -DVAULT_LAB=1 -DCOLD_LAB=1 -DSTREAM_LAB=1 -DWITNESS_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: witness witness-check witness-host
build/witness.so: workflows/triage/witness.c
	mkdir -p build
	$(CC) $(RECEIPT_CFLAGS) -fPIC -shared -Wl,-z,defs,-z,noexecstack -o $@ $<
witness-host: build/witness.so
	python3 x64/witness_test.py
witness: build/witness.img witness-host
	python3 x64/test.py --witness
witness-check: build/witness.img
	python3 x64/test.py --witness-check

# Separate read-only ranking experiment. NumPy only needed to retrain.
RANK = workflows/triage/rank
build/rank_params.h: $(RANK).py $(RANK)_weights.json workflows/triage/backup_trial/trial.py
	mkdir -p build
	python3 $(RANK).py --header >$@.tmp && mv $@.tmp $@
build/rank.bin: $(RANK).c build/rank_params.h x64/receipts.ld
	$(CC) $(RECEIPT_CFLAGS) -Ibuild -fpie -fno-asynchronous-unwind-tables -fno-jump-tables -fcf-protection=none -mgeneral-regs-only -mno-red-zone -c -o build/rank.o $<
	$(LD) --defsym=batch_entry=rank_batch -T x64/receipts.ld -o build/rank.elf build/rank.o
	objcopy -O binary -j .text build/rank.elf $@
build/rank.img: x64/boot.asm x64/task.inc x64/timer.inc x64/observed.inc build/rank.bin
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DOBS_TASK=1 -DRANK_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: rank-train rank-check rank
rank-train:
	mkdir -p build
	OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 $(RANK).py --train >build/rank_fit.json
	cmp build/rank_fit.json $(RANK)_weights.json
rank-check: build/rank.img
	python3 x64/test.py --rank-check
rank: build/rank.img
	python3 x64/test.py --rank

# Emulated keyboard + dedicated serial/marker. Never attach a real disk.
build/pause.img: x64/boot.asm x64/task.inc x64/timer.inc x64/observed.inc x64/stream.inc x64/vault.inc x64/witness.inc x64/pause.inc build/observed.bin build/witness.bin
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DOBS_TASK=1 -DVAULT_LAB=1 -DCOLD_LAB=1 -DSTREAM_LAB=1 -DWITNESS_LAB=1 -DPAUSE_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: pause pause-check
pause: build/pause.img
	python3 x64/test.py --pause
pause-check: build/pause.img
	python3 x64/test.py --pause-check

# Crash-only sender tests: disposable local SQLite and the Seed 34 guest.
.PHONY: sender sender-check
sender: build/pause.img
	python3 x64/test.py --sender
sender-check: build/pause.img
	python3 x64/test.py --sender-check

# Offline backup review. Same freestanding C source for the host harness.
RESTORE_SRC = workflows/triage/restore.c workflows/triage/witness.c
build/restore.so: $(RESTORE_SRC)
	mkdir -p build
	$(CC) $(RECEIPT_CFLAGS) -fPIC -shared -Wl,-z,defs,-z,noexecstack -o $@ $(RESTORE_SRC)
.PHONY: restore-check restore
restore-check: build/pause.img build/restore.so
	python3 x64/test.py --restore-check
restore: build/pause.img build/restore.so
	python3 x64/test.py --restore

# Optional cross-check on an emulated ARMv8 core without a guest OS.
CC_ARM ?= clang
LD_ARM ?= ld.lld
ARMCFLAGS = --target=aarch64-none-elf -std=c11 -Wall -Wextra -Werror -Os -ffreestanding -fno-builtin -fno-stack-protector -mgeneral-regs-only
build/restore-arm.elf: $(RESTORE_SRC) arm64/start.S arm64/restore.c arm64/restore.ld
	mkdir -p build
	$(CC_ARM) --target=aarch64-none-elf -c arm64/start.S -o build/start-arm.o
	$(CC_ARM) $(ARMCFLAGS) -c arm64/restore.c -o build/harness-arm.o
	$(CC_ARM) $(ARMCFLAGS) -c workflows/triage/restore.c -o build/restore-arm.o
	$(CC_ARM) $(ARMCFLAGS) -c workflows/triage/witness.c -o build/witness-arm.o
	$(LD_ARM) --no-undefined -T arm64/restore.ld -o $@ build/start-arm.o build/harness-arm.o build/restore-arm.o build/witness-arm.o
.PHONY: restore-arm
restore-arm: build/pause.img build/restore.so build/restore-arm.elf
	python3 x64/test.py --restore-arm

# Separately retained confirmed work and receipt-only guest requests.
build/progress.so: $(RESTORE_SRC) workflows/triage/progress.c
	mkdir -p build
	$(CC) $(RECEIPT_CFLAGS) -fPIC -shared -Wl,-z,defs,-z,noexecstack -o $@ $^
build/progress.img: x64/boot.asm x64/task.inc x64/timer.inc x64/observed.inc x64/stream.inc x64/vault.inc x64/witness.inc x64/pause.inc build/observed.bin build/witness.bin
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DOBS_TASK=1 -DVAULT_LAB=1 -DCOLD_LAB=1 -DSTREAM_LAB=1 -DWITNESS_LAB=1 -DPAUSE_LAB=1 -DPROGRESS_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: progress progress-check
progress-check: build/progress.img build/progress.so build/restore.so
	python3 x64/test.py --progress-check
progress: build/progress.img build/progress.so build/restore.so
	python3 x64/test.py --progress

build/progress-arm.elf: $(RESTORE_SRC) workflows/triage/progress.c arm64/start.S arm64/restore.c arm64/restore.ld
	mkdir -p build
	$(CC_ARM) --target=aarch64-none-elf -c arm64/start.S -o build/p-start-arm.o
	$(CC_ARM) $(ARMCFLAGS) -DPROGRESS_LAB -c arm64/restore.c -o build/p-harness-arm.o
	$(CC_ARM) $(ARMCFLAGS) -c workflows/triage/restore.c -o build/p-restore-arm.o
	$(CC_ARM) $(ARMCFLAGS) -c workflows/triage/witness.c -o build/p-witness-arm.o
	$(CC_ARM) $(ARMCFLAGS) -c workflows/triage/progress.c -o build/p-progress-arm.o
	$(LD_ARM) --no-undefined -T arm64/restore.ld -o $@ build/p-start-arm.o build/p-harness-arm.o build/p-restore-arm.o build/p-witness-arm.o build/p-progress-arm.o
.PHONY: progress-arm
progress-arm: build/progress.img build/progress.so build/restore.so build/progress-arm.elf
	python3 x64/test.py --progress-arm

# Discrete nine-cell simulation only. No motor or sensor adapter.
build/motion.bin: workflows/motion/step.c x64/receipts.ld
	mkdir -p build
	$(CC) $(RECEIPT_CFLAGS) -fpie -fno-asynchronous-unwind-tables -fno-jump-tables -fcf-protection=none -mgeneral-regs-only -mno-red-zone -c -o build/motion.o $<
	$(LD) --defsym=batch_entry=sim_step -T x64/receipts.ld -o build/motion.elf build/motion.o
	objcopy -O binary -j .text build/motion.elf $@
build/motion.so: workflows/motion/step.c
	mkdir -p build
	$(CC) $(RECEIPT_CFLAGS) -fPIC -shared -Wl,-z,defs,-z,noexecstack -o $@ $<
build/motion.img: x64/boot.asm x64/task.inc x64/timer.inc x64/observed.inc x64/motion.inc x64/planner.inc build/motion.bin
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DOBS_TASK=1 -DMOTION_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: motion motion-check
motion-check: build/motion.img build/motion.so
	python3 x64/test.py --motion-check
motion: build/motion.img build/motion.so
	python3 x64/test.py --motion

build/motion-arm.elf: workflows/motion/step.c arm64/start.S arm64/motion.c arm64/restore.ld
	mkdir -p build
	$(CC_ARM) --target=aarch64-none-elf -c arm64/start.S -o build/m-start-arm.o
	$(CC_ARM) $(ARMCFLAGS) -c arm64/motion.c -o build/m-harness-arm.o
	$(CC_ARM) $(ARMCFLAGS) -c workflows/motion/step.c -o build/m-step-arm.o
	$(LD_ARM) --no-undefined --defsym=check_backups=motion_main -T arm64/restore.ld -o $@ build/m-start-arm.o build/m-harness-arm.o build/m-step-arm.o
.PHONY: motion-arm
motion-arm: build/motion.img build/motion.so build/motion-arm.elf
	python3 x64/test.py --motion-arm

# Independent synthetic library branches. Local keys are not serial opcodes.
build/library.bin: workflows/library/branch.c x64/receipts.ld
	mkdir -p build
	$(CC) $(RECEIPT_CFLAGS) -fpie -fno-asynchronous-unwind-tables -fno-jump-tables -fcf-protection=none -mgeneral-regs-only -mno-red-zone -c -o build/library.o $<
	$(LD) --defsym=batch_entry=branch_step -T x64/receipts.ld -o build/library.elf build/library.o
	objcopy -O binary -j .text build/library.elf $@
build/library.img: x64/boot.asm x64/library.inc build/library.bin
	nasm -DLIBRARY_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
build/library-arm.elf: workflows/library/branch.c arm64/start.S arm64/library.c arm64/restore.ld
	mkdir -p build
	$(CC_ARM) --target=aarch64-none-elf -c arm64/start.S -o build/l-start-arm.o
	$(CC_ARM) $(ARMCFLAGS) -c arm64/library.c -o build/l-harness-arm.o
	$(CC_ARM) $(ARMCFLAGS) -c workflows/library/branch.c -o build/l-step-arm.o
	$(LD_ARM) --no-undefined --defsym=check_backups=library_main -T arm64/restore.ld -o $@ build/l-start-arm.o build/l-harness-arm.o build/l-step-arm.o
.PHONY: library library-arm
library: build/library.img
	python3 x64/library_test.py
library-arm: build/library.img build/library-arm.elf
	python3 x64/library_test.py --arm

# Bounded self-compiling Lisp. The bootstrap record contains A bytecode and B source.
build/bootstrap.dat: lisp/compiler.lisp lisp/bootstrap.py
	mkdir -p build
	python3 lisp/bootstrap.py
build/lisp.bin: lisp/vm.c x64/receipts.ld
	mkdir -p build
	$(CC) $(RECEIPT_CFLAGS) -fpie -fno-asynchronous-unwind-tables -fno-jump-tables -fcf-protection=none -mgeneral-regs-only -mno-red-zone -fstack-usage -c -o build/lisp.o $<
	$(LD) --defsym=batch_entry=evaluate -T x64/receipts.ld -o build/lisp.elf build/lisp.o
	objcopy -O binary -j .text build/lisp.elf $@
build/lisp.img: x64/boot.asm x64/task.inc x64/timer.inc x64/lisp.inc build/lisp.bin build/bootstrap.dat
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DOBS_TASK=1 -DLISP_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: lisp lisp-check
lisp-check: build/lisp.img
	python3 x64/lisp_test.py --check
lisp: build/lisp.img
	python3 x64/lisp_test.py

# Standalone PS/2 + VGA exercise; no serial port or writable disk.
build/desk.img: x64/boot.asm x64/task.inc x64/timer.inc x64/lisp.inc x64/desk.inc build/lisp.bin build/bootstrap.dat
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DOBS_TASK=1 -DLISP_LAB=1 -DDESK_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: desk
desk: build/desk.img
	python3 x64/desk_test.py

# Isolated shadow orders for four synthetic checks. No scheduling authority.
build/window.img: x64/boot.asm x64/task.inc x64/timer.inc x64/lisp.inc x64/window.inc build/lisp.bin build/bootstrap.dat
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DOBS_TASK=1 -DLISP_LAB=1 -DWINDOW_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
build/window-check.so: lisp/vm.c
	mkdir -p build
	$(CC) -std=c11 -O2 -Wall -Werror -fPIC -shared -o $@ $<
.PHONY: window window-check
window-check: build/window.img build/window-check.so
	python3 workflows/window/dev.py
	python3 x64/window_test.py --check
window: window-check
	python3 x64/window_test.py --trial
	python3 workflows/window/audit.py

# Volatile, operator-selected simulation. No system scheduling interface.
build/selection.dat: workflows/window/fixture.py workflows/window/protected.lisp lisp/bootstrap.py lisp/compiler.lisp
	mkdir -p build
	python3 workflows/window/fixture.py
build/select.bin: workflows/window/check.c x64/receipts.ld
	mkdir -p build
	$(CC) $(RECEIPT_CFLAGS) -fpie -fno-asynchronous-unwind-tables -fno-jump-tables -fcf-protection=none -mgeneral-regs-only -mno-red-zone -fstack-usage -c -o build/select.o $<
	$(LD) --defsym=batch_entry=select_order -T x64/receipts.ld -o build/select.elf build/select.o
	objcopy -O binary -j .text build/select.elf $@
build/select.img: x64/boot.asm x64/task.inc x64/timer.inc x64/lisp.inc x64/select.inc x64/select_screen.inc build/lisp.bin build/bootstrap.dat build/select.bin build/selection.dat
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DOBS_TASK=1 -DLISP_LAB=1 -DDESK_LAB=1 -DSELECT_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: select
select: build/select.img build/desk.img
	python3 x64/select_test.py

# QEMU harness only. Requires a new, marked throwaway primary ATA file.
build/keep.dat: build/selection.dat workflows/window/keep.py workflows/window/score.py workflows/window/seeds.json
	python3 workflows/window/keep.py
build/keep.img: build/select.img build/keep.dat x64/vault.inc x64/keep.inc
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DOBS_TASK=1 -DLISP_LAB=1 -DDESK_LAB=1 -DSELECT_LAB=1 -DKEEP_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: keep
keep: build/keep.img build/desk.img
	python3 x64/keep_test.py

# Keyboard intake on a new disposable journal. Use the supplied harness only.
build/inbox.dat: build/selection.dat workflows/window/inbox.py
	python3 workflows/window/inbox.py
build/inbox.img: build/select.img build/inbox.dat x64/vault.inc x64/inbox.inc x64/editor.inc
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DOBS_TASK=1 -DLISP_LAB=1 -DDESK_LAB=1 -DSELECT_LAB=1 -DKEEP_LAB=1 -DINBOX_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: inbox
inbox: build/inbox.img build/desk.img
	python3 x64/inbox_test.py

# Two distinct VM-only media. Never attach existing drives.
build/twin.img: build/inbox.img x64/twin.inc
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DOBS_TASK=1 -DLISP_LAB=1 -DDESK_LAB=1 -DSELECT_LAB=1 -DKEEP_LAB=1 -DINBOX_LAB=1 -DTWIN_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: twin
twin: build/twin.img build/desk.img
	python3 x64/twin_test.py

# Same two disposable media as Seed 46, plus supervisor PIT diagnostics.
build/clock-vm.bin: lisp/vm.c x64/receipts.ld
	mkdir -p build
	$(CC) $(filter-out -Os,$(RECEIPT_CFLAGS)) -O2 -fpie -fno-asynchronous-unwind-tables -fno-jump-tables -fcf-protection=none -mgeneral-regs-only -mno-red-zone -fstack-usage -c -o build/clock-vm.o $<
	$(LD) --defsym=batch_entry=evaluate -T x64/receipts.ld -o build/clock-vm.elf build/clock-vm.o
	objcopy -O binary -j .text build/clock-vm.elf $@
build/clock.img: build/twin.img build/clock-vm.bin x64/clock.inc
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DOBS_TASK=1 -DLISP_LAB=1 -DDESK_LAB=1 -DSELECT_LAB=1 -DKEEP_LAB=1 -DINBOX_LAB=1 -DTWIN_LAB=1 -DCLOCK_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: clock clock-check
clock-check: build/clock.img build/desk.img
	python3 x64/clock_test.py --controls
clock: clock-check
	python3 x64/clock_test.py --series

# The two-drive keyboard lab plus volatile, isolated outcome review.
build/flow.img: build/clock.img x64/flow.inc build/observed.bin build/witness.bin
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DOBS_TASK=1 -DLISP_LAB=1 -DDESK_LAB=1 -DSELECT_LAB=1 -DKEEP_LAB=1 -DINBOX_LAB=1 -DTWIN_LAB=1 -DCLOCK_LAB=1 -DFLOW_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: flow
flow: build/flow.img build/desk.img
	python3 x64/flow_test.py

# New role markers and independent local outcome log; emulated disks only.
build/ledger.img: build/flow.img x64/ledger.inc x64/ledger_ui.inc
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DOBS_TASK=1 -DLISP_LAB=1 -DDESK_LAB=1 -DSELECT_LAB=1 -DKEEP_LAB=1 -DINBOX_LAB=1 -DTWIN_LAB=1 -DCLOCK_LAB=1 -DFLOW_LAB=1 -DLEDGER_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: ledger
ledger: build/ledger.img build/desk.img
	python3 x64/ledger_test.py

# Separate simulated sender and recipient, private UART relay only.
LINK_FLAGS := -DUSER_TASK=1 -DTIMER_TASK=1 -DOBS_TASK=1 -DLISP_LAB=1 -DDESK_LAB=1 -DSELECT_LAB=1 -DKEEP_LAB=1 -DINBOX_LAB=1 -DTWIN_LAB=1 -DCLOCK_LAB=1 -DFLOW_LAB=1 -DLEDGER_LAB=1 -DLINK_LAB=1
build/send.img: build/ledger.img x64/link.inc
	nasm $(LINK_FLAGS) -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
build/peer.img: build/ledger.img x64/link.inc
	nasm $(LINK_FLAGS) -DPEER_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: link
link: build/send.img build/peer.img build/desk.img
	python3 x64/link_test.py

# Recipient acceptance keeper. No physical drive or network transport.
build/keeper.bin: workflows/triage/keeper.c x64/receipts.ld
	mkdir -p build
	$(CC) $(RECEIPT_CFLAGS) -fpie -fno-asynchronous-unwind-tables -fno-jump-tables -fcf-protection=none -mgeneral-regs-only -mno-red-zone -c -o build/keeper.o $<
	$(LD) --defsym=batch_entry=keeper_check -T x64/receipts.ld -o build/keeper.elf build/keeper.o
	objcopy -O binary -j .text build/keeper.elf $@
build/keeper.so: workflows/triage/keeper.c
	mkdir -p build
	$(CC) $(RECEIPT_CFLAGS) -fPIC -shared -o $@ $<
build/keeper-arm.elf: workflows/triage/keeper.c arm64/start.S arm64/keeper.c arm64/restore.ld
	mkdir -p build
	$(CC_ARM) --target=aarch64-none-elf -c arm64/start.S -o build/k-start-arm.o
	$(CC_ARM) $(ARMCFLAGS) -c arm64/keeper.c -o build/k-harness-arm.o
	$(CC_ARM) $(ARMCFLAGS) -c workflows/triage/keeper.c -o build/k-check-arm.o
	$(LD_ARM) --no-undefined -T arm64/restore.ld -o $@ build/k-start-arm.o build/k-harness-arm.o build/k-check-arm.o
build/keeper.img: build/peer.img build/keeper.bin x64/keeper.inc
	nasm $(LINK_FLAGS) -DPEER_LAB=1 -DKEEPER_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: keeper keeper-arm
keeper: build/keeper.img build/send.img build/desk.img build/keeper.so
	python3 x64/keeper_test.py
keeper-arm: build/keeper-arm.elf build/keeper.so build/send.img build/peer.img build/desk.img
	python3 x64/keeper_test.py --arm

# New disposable media only. One-way ledger -> private UART handoff.
build/route.img: build/send.img x64/route.inc
	nasm $(LINK_FLAGS) -DROUTE_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: route
route: build/route.img build/keeper.img build/peer.img build/desk.img
	python3 x64/route_test.py

# Local RTC one-shot review; separate disposable media IDs.
build/due.img: build/route.img x64/due.inc x64/rtc.inc x64/ledger_ui.inc x64/flow.inc x64/vault.inc
	nasm $(LINK_FLAGS) -DROUTE_LAB=1 -DDUE_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: due
due: build/due.img build/keeper.img build/peer.img build/desk.img
	python3 x64/due_test.py

# Kernel idle wake experiment, same synthetic lab and disk format.
build/idle.img: build/due.img x64/idle.inc x64/timer.inc x64/boot.asm x64/select.inc
	nasm $(LINK_FLAGS) -DROUTE_LAB=1 -DDUE_LAB=1 -DIDLE_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: idle
idle: build/idle.img build/keeper.img build/peer.img build/desk.img
	python3 x64/idle_test.py

# Two local one-shot checks, one disposable journal per lane, no UART.
build/pair.img: build/idle.img x64/pair.inc x64/twin.inc x64/select_screen.inc
	nasm $(LINK_FLAGS) -DIDLE_LAB=1 -DPAIR_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: pair
pair: build/pair.img build/desk.img
	python3 x64/pair_test.py

# Four bounded jobs on one new, marked, disposable master.
build/shared.img: build/pair.img
	nasm $(LINK_FLAGS) -DIDLE_LAB=1 -DPAIR_LAB=1 -DSHARED_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: shared
shared: build/shared.img build/desk.img
	python3 x64/shared_test.py

# Alternate the open and terminal records with one independent commitment.
build/reuse.img: build/shared.img x64/reuse.inc
	nasm $(LINK_FLAGS) -DIDLE_LAB=1 -DPAIR_LAB=1 -DSHARED_LAB=1 -DREUSE_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: reuse
reuse: build/reuse.img build/desk.img
	python3 x64/reuse_test.py

# Progress checked independently of the queue. Only disposable virtual media.
build/progress59.img: build/reuse.img x64/progress59.inc
	nasm $(LINK_FLAGS) -DIDLE_LAB=1 -DPAIR_LAB=1 -DSHARED_LAB=1 -DREUSE_LAB=1 -DPROGRESS59_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: progress59
progress59: build/progress59.img build/desk.img
	python3 x64/progress59_test.py

# One schedule batch, manual UART handoff to an isolated Seed 51 guest.
build/handoff.img: build/progress59.img x64/handoff.inc x64/link.inc
	nasm $(LINK_FLAGS) -DIDLE_LAB=1 -DPAIR_LAB=1 -DSHARED_LAB=1 -DREUSE_LAB=1 -DPROGRESS59_LAB=1 -DHANDOFF_LAB=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: handoff
handoff: build/handoff.img build/keeper.img build/peer.img build/desk.img
	python3 x64/handoff_test.py

# Read-only four-disk evidence comparison; the checker consumes raw sectors.
RECON61 = workflows/triage/reconcile.c
build/reconcile.so: $(RECON61)
	@mkdir -p build
	$(CC) $(RECEIPT_CFLAGS) -fPIC -shared -Wl,-z,defs,-z,noexecstack -o $@ $<
build/reconcile.bin: $(RECON61) x64/reconcile.c x64/reconcile.ld
	@mkdir -p build
	$(CC) $(RECEIPT_CFLAGS) -fno-pie -fno-asynchronous-unwind-tables -fcf-protection=none -mgeneral-regs-only -mno-red-zone -c $(RECON61) -o build/compare61.o
	$(CC) $(RECEIPT_CFLAGS) -fno-pie -fno-asynchronous-unwind-tables -fcf-protection=none -mgeneral-regs-only -mno-red-zone -c x64/reconcile.c -o build/read61.o
	$(LD) -T x64/reconcile.ld -o build/read61.elf build/read61.o build/compare61.o
	objcopy -O binary -j .text build/read61.elf $@
build/reconcile.img: x64/boot.asm build/reconcile.bin
	nasm -DRECONCILE61=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
build/reconcile-arm.elf: $(RECON61) arm64/start.S arm64/reconcile.c arm64/restore.ld
	@mkdir -p build
	$(CC_ARM) --target=aarch64-none-elf -c arm64/start.S -o build/start61-arm.o
	$(CC_ARM) $(ARMCFLAGS) -c arm64/reconcile.c -o build/read61-arm.o
	$(CC_ARM) $(ARMCFLAGS) -c $(RECON61) -o build/compare61-arm.o
	$(LD_ARM) --no-undefined -T arm64/restore.ld -o $@ build/start61-arm.o build/read61-arm.o build/compare61-arm.o
.PHONY: reconcile
reconcile: build/reconcile.img build/reconcile-arm.elf build/reconcile.so build/handoff.img build/keeper.img build/peer.img build/desk.img
	python3 -u x64/reconcile_test.py

# Seed 62: exact batch correlation only; no authentication or live network.
BATCH62_CFLAGS = $(RECEIPT_CFLAGS) -DBATCH62 -fpie -fno-asynchronous-unwind-tables -fno-jump-tables -fcf-protection=none -mgeneral-regs-only -mno-red-zone
build/descriptor62.bin: workflows/triage/batch62.c x64/receipts.ld
	@mkdir -p build
	$(CC) $(BATCH62_CFLAGS) -c -o build/descriptor62.o $<
	$(LD) --defsym=batch_entry=check62 -T x64/receipts.ld -o build/descriptor62.elf build/descriptor62.o
	objcopy -O binary -j .text build/descriptor62.elf $@
build/keeper62.bin: workflows/triage/keeper.c x64/receipts.ld
	@mkdir -p build
	$(CC) $(BATCH62_CFLAGS) -c -o build/keeper62.o $<
	$(LD) --defsym=batch_entry=keeper_check -T x64/receipts.ld -o build/keeper62.elf build/keeper62.o
	objcopy -O binary -j .text build/keeper62.elf $@
build/batch62.img: build/handoff.img x64/link.inc x64/vault.inc x64/select_screen.inc x64/twin.inc
	nasm $(LINK_FLAGS) -DIDLE_LAB=1 -DPAIR_LAB=1 -DSHARED_LAB=1 -DREUSE_LAB=1 -DPROGRESS59_LAB=1 -DHANDOFF_LAB=1 -DBATCH62=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
build/accept62.img: build/keeper.img build/descriptor62.bin build/keeper62.bin x64/batch62.inc x64/link.inc x64/vault.inc x64/twin.inc x64/select_screen.inc
	nasm $(LINK_FLAGS) -DPEER_LAB=1 -DKEEPER_LAB=1 -DBATCH62=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
build/check62.so: $(RECON61)
	@mkdir -p build
	$(CC) $(RECEIPT_CFLAGS) -DBATCH62 -fPIC -shared -Wl,-z,defs,-z,noexecstack -o $@ $<
build/check62.bin: $(RECON61) x64/reconcile.c x64/reconcile.ld
	@mkdir -p build
	$(CC) $(RECEIPT_CFLAGS) -DBATCH62 -fno-pie -fno-asynchronous-unwind-tables -fcf-protection=none -mgeneral-regs-only -mno-red-zone -c $(RECON61) -o build/compare62.o
	$(CC) $(RECEIPT_CFLAGS) -DBATCH62 -fno-pie -fno-asynchronous-unwind-tables -fcf-protection=none -mgeneral-regs-only -mno-red-zone -c x64/reconcile.c -o build/read62.o
	$(LD) -T x64/reconcile.ld -o build/read62.elf build/read62.o build/compare62.o
	objcopy -O binary -j .text build/read62.elf $@
build/check62.img: x64/boot.asm build/check62.bin
	nasm -DRECONCILE61=1 -DBATCH62=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: batch62
batch62: build/batch62.img build/accept62.img build/check62.img build/check62.so build/reconcile.img build/reconcile.so build/keeper.img build/desk.img
	python3 -u x64/batch62_test.py

# Seed 63: selected fictional snapshot -> one-use metadata projection.
build/check62.bin build/reconcile.bin: x64/ata_read.h
WS63_FLAGS := -DRECONCILE61=1 -DUSER_TASK=1 -DTIMER_TASK=1 -DDESK_LAB=1 -DCLOCK_LAB=1 -DWORKSPACE63=1
WS63_CFLAGS = $(RECEIPT_CFLAGS) -fno-pie -fno-asynchronous-unwind-tables -fcf-protection=none -mgeneral-regs-only -mno-red-zone
build/workspace.bin: x64/workspace.c x64/ata_read.h workflows/workspace/view.c x64/reconcile.ld
	@mkdir -p build
	$(CC) $(WS63_CFLAGS) -c x64/workspace.c -o build/workspace.o
	$(CC) $(WS63_CFLAGS) -c workflows/workspace/view.c -o build/view63.o
	$(LD) -T x64/reconcile.ld -o build/workspace.elf build/workspace.o build/view63.o
	objcopy -O binary -j .text build/workspace.elf $@
build/workspace.img: x64/boot.asm x64/task.inc x64/timer.inc x64/workspace.inc x64/clock.inc x64/plan63.inc build/workspace.bin
	nasm $(WS63_FLAGS) -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: workspace63
workspace63: build/workspace.img build/desk.img
	python3 -u x64/workspace_test.py

# Seed 64: only synthetic, separately marked virtual media accept edits.
build/edit64.bin: x64/workspace.c x64/edit64.h x64/ata_read.h workflows/workspace/view.c x64/reconcile.ld
	@mkdir -p build
	$(CC) $(WS63_CFLAGS) -DEDIT64 -c x64/workspace.c -o build/edit64.o
	$(CC) $(WS63_CFLAGS) -c workflows/workspace/view.c -o build/edit64-view.o
	$(LD) -T x64/reconcile.ld -o build/edit64.elf build/edit64.o build/edit64-view.o
	objcopy -O binary -j .text build/edit64.elf $@
build/edit64.img: build/workspace.img build/edit64.bin
	nasm $(WS63_FLAGS) -DEDIT64=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: edit64
edit64: build/edit64.img build/desk.img
	python3 -u x64/edit64_test.py

# Seed 65: one separately retained history drive per fictional workspace.
build/pair65.bin: x64/workspace.c x64/edit64.h x64/pair65.h x64/ata_read.h workflows/workspace/view.c x64/reconcile.ld
	@mkdir -p build
	$(CC) $(WS63_CFLAGS) -DEDIT64 -DPAIR65 -c x64/workspace.c -o build/pair65.o
	$(CC) $(WS63_CFLAGS) -c workflows/workspace/view.c -o build/pair65-view.o
	$(LD) -T x64/reconcile.ld -o build/pair65.elf build/pair65.o build/pair65-view.o
	objcopy -O binary -j .text build/pair65.elf $@
build/pair65.img: build/edit64.img build/pair65.bin
	nasm $(WS63_FLAGS) -DEDIT64=1 -DPAIR65=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: pair65
pair65: build/pair65.img build/desk.img
	python3 -u x64/pair65_test.py

# Seed 66: persisted source text, no boot-time submission.
NOTE66_FLAGS := -DUSER_TASK=1 -DTIMER_TASK=1 -DOBS_TASK=1 -DLISP_LAB=1 -DDESK_LAB=1 -DCLOCK_LAB=1 -DNOTE66=1
build/note66.bin: x64/note66.c x64/ata_read.h x64/reconcile.ld
	@mkdir -p build
	$(CC) $(WS63_CFLAGS) -c x64/note66.c -o build/note66.o
	$(LD) -T x64/reconcile.ld -o build/note66.elf build/note66.o
	objcopy -O binary -j .text build/note66.elf $@
build/note66.img: build/desk.img build/clock-vm.bin build/note66.bin x64/note66.inc x64/clock.inc
	nasm $(NOTE66_FLAGS) -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: note66
note66: build/note66.img
	python3 -u x64/note66_test.py

# Seed 67: editor only. A draft cannot become a running application.
build/edit67.bin: x64/note66.c x64/edit67.h x64/ata_read.h x64/reconcile.ld
	@mkdir -p build
	$(CC) $(WS63_CFLAGS) -DEDIT67 -c x64/note66.c -o build/edit67.o
	$(LD) -T x64/reconcile.ld -o build/edit67.elf build/edit67.o
	objcopy -O binary -j .text build/edit67.elf $@
build/edit67.img: build/note66.img build/edit67.bin
	nasm $(NOTE66_FLAGS) -DEDIT67=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: edit67
edit67: build/edit67.img
	python3 -u x64/edit67_test.py

build/compile68.bin: x64/note66.c x64/edit67.h x64/compile68.h x64/ata_read.h x64/reconcile.ld
	mkdir -p build
	$(CC) $(WS63_CFLAGS) -DEDIT67 -DCOMPILE68 -c x64/note66.c -o build/compile68.o
	$(LD) -T x64/reconcile.ld -o build/compile68.elf build/compile68.o
	objcopy -O binary -j .text build/compile68.elf $@
build/compile68.img: build/edit67.img build/compile68.bin x64/lisp.inc x64/timer.inc x64/note66.inc x64/boot.asm
	nasm $(NOTE66_FLAGS) -DEDIT67=1 -DCOMPILE68=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: compile68
compile68: build/compile68.img
	python3 -u x64/compile68_test.py

# Seed 69: volatile, separately approved compiler trials. Never run a product.
build/trial69.bin: x64/note66.c x64/edit67.h x64/compile68.h x64/trial69.h x64/ata_read.h x64/reconcile.ld
	mkdir -p build
	$(CC) $(WS63_CFLAGS) -DEDIT67 -DCOMPILE68 -DTRIAL69 -c x64/note66.c -o build/trial69.o
	$(LD) -T x64/reconcile.ld -o build/trial69.elf build/trial69.o
	objcopy -O binary -j .text build/trial69.elf $@
build/trial69.img: build/compile68.img build/trial69.bin x64/lisp.inc x64/timer.inc x64/note66.inc x64/boot.asm
	nasm $(NOTE66_FLAGS) -DEDIT67=1 -DCOMPILE68=1 -DTRIAL69=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: trial69
trial69: build/trial69.img
	python3 -u x64/trial69_test.py

# Seed 70: independently validated, volatile incident table.
build/policy70.bin: x64/note66.c x64/edit67.h x64/compile68.h x64/policy70.h workflows/triage/policy.c x64/ata_read.h x64/reconcile.ld
	mkdir -p build
	$(CC) $(WS63_CFLAGS) -DEDIT67 -DCOMPILE68 -DPOLICY70 -c x64/note66.c -o build/policy70.o
	$(LD) -T x64/reconcile.ld -o build/policy70.elf build/policy70.o
	objcopy -O binary -j .text build/policy70.elf $@
build/policy70.img: build/trial69.img build/policy70.bin x64/lisp.inc x64/timer.inc x64/note66.inc x64/clock.inc x64/boot.asm
	nasm $(NOTE66_FLAGS) -DEDIT67=1 -DCOMPILE68=1 -DPOLICY70=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: policy70
policy70: build/policy70.img
	python3 -u x64/policy70_test.py

build/history71.bin: x64/note66.c x64/edit67.h x64/compile68.h x64/policy70.h x64/history71.h workflows/triage/policy.c x64/ata_read.h x64/history71.ld
	mkdir -p build
	$(CC) $(WS63_CFLAGS) -DEDIT67 -DCOMPILE68 -DPOLICY70 -DHISTORY71 -c x64/note66.c -o build/history71.o
	$(LD) -T x64/history71.ld -o build/history71.elf build/history71.o
	objcopy -O binary -j .text build/history71.elf $@
build/history71.img: build/policy70.img build/history71.bin x64/lisp.inc x64/timer.inc x64/note66.inc x64/clock.inc x64/boot.asm
	nasm $(NOTE66_FLAGS) -DEDIT67=1 -DCOMPILE68=1 -DPOLICY70 -DHISTORY71=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: history71
history71: build/history71.img
	python3 -u x64/history71_test.py

build/fresh72.bin: build/history71.bin x64/fresh72.h x64/history71.ld
	mkdir -p build
	$(CC) $(WS63_CFLAGS) -DEDIT67 -DCOMPILE68 -DPOLICY70 -DHISTORY71 -DFRESH72 -c x64/note66.c -o build/fresh72.o
	$(LD) -T x64/history71.ld -o build/fresh72.elf build/fresh72.o
	objcopy -O binary -j .text build/fresh72.elf $@
build/fresh72.img: build/history71.img build/fresh72.bin x64/boot.asm
	nasm $(NOTE66_FLAGS) -DEDIT67=1 -DCOMPILE68=1 -DPOLICY70 -DHISTORY71=1 -DFRESH72=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: fresh72
fresh72: build/fresh72.img
	python3 -u x64/fresh72_test.py

build/unique73.bin: build/fresh72.bin x64/fresh72.h x64/history71.ld
	mkdir -p build
	$(CC) $(WS63_CFLAGS) -DEDIT67 -DCOMPILE68 -DPOLICY70 -DHISTORY71 -DFRESH72 -DUNIQUE73 -c x64/note66.c -o build/unique73.o
	$(LD) -T x64/history71.ld -o build/unique73.elf build/unique73.o
	objcopy -O binary -j .text build/unique73.elf $@
build/unique73.img: build/fresh72.img build/unique73.bin x64/boot.asm
	nasm $(NOTE66_FLAGS) -DEDIT67=1 -DCOMPILE68=1 -DPOLICY70 -DHISTORY71=1 -DFRESH72=1 -DUNIQUE73=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: unique73
unique73: build/unique73.img build/triage.so
	python3 -u x64/unique73_test.py

# Explicit per-job cycle/run identifiers, no change to the worker table.
build/cycle74.bin: build/unique73.bin x64/cycle74.h x64/history71.ld
	mkdir -p build
	$(CC) $(WS63_CFLAGS) -DEDIT67 -DCOMPILE68 -DPOLICY70 -DHISTORY71 -DFRESH72 -DUNIQUE73 -DCYCLE74 -c x64/note66.c -o build/cycle74.o
	$(LD) -T x64/history71.ld -o build/cycle74.elf build/cycle74.o
	objcopy -O binary -j .text build/cycle74.elf $@
build/cycle74.img: build/unique73.img build/cycle74.bin x64/boot.asm
	nasm $(NOTE66_FLAGS) -DEDIT67=1 -DCOMPILE68=1 -DPOLICY70 -DHISTORY71=1 -DFRESH72=1 -DUNIQUE73=1 -DCYCLE74=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: cycle74
cycle74: build/cycle74.img build/triage.so
	python3 -u x64/cycle74_test.py

# Standalone recovery: replace the rule drive with an offline archive.
build/archive75.bin: build/cycle74.bin x64/archive75.h
	mkdir -p build
	$(CC) $(WS63_CFLAGS) -DEDIT67 -DCOMPILE68 -DPOLICY70 -DHISTORY71 -DFRESH72 -DUNIQUE73 -DCYCLE74 -DARCHIVE75 -c x64/note66.c -o build/archive75.o
	$(LD) -T x64/history71.ld -o build/archive75.elf build/archive75.o
	objcopy -O binary -j .text build/archive75.elf $@
build/archive75.img: build/cycle74.img build/archive75.bin x64/boot.asm
	nasm $(NOTE66_FLAGS) -DEDIT67=1 -DCOMPILE68=1 -DPOLICY70 -DHISTORY71=1 -DFRESH72=1 -DUNIQUE73=1 -DCYCLE74=1 -DARCHIVE75=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: archive75
archive75: build/archive75.img build/triage.so
	python3 -u x64/archive75_test.py

build/direct75.img: build/archive75.img build/archive75.bin x64/boot.asm x64/lisp.inc x64/note66.inc x64/timer.inc x64/clock.inc
	nasm $(NOTE66_FLAGS) -DEDIT67=1 -DCOMPILE68=1 -DPOLICY70 -DHISTORY71=1 -DFRESH72=1 -DUNIQUE73=1 -DCYCLE74=1 -DARCHIVE75=1 -DDIRECT75=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: direct75
direct75: build/direct75.img build/archive75.img build/triage.so
	python3 -u x64/direct75_test.py

# Candidate recovery image. The two earlier diagnostic builds are retained.
build/clean75.bin: build/archive75.bin x64/archive75.h
	mkdir -p build
	$(CC) $(WS63_CFLAGS) -DEDIT67 -DCOMPILE68 -DPOLICY70 -DHISTORY71 -DFRESH72 -DUNIQUE73 -DCYCLE74 -DARCHIVE75 -DCLEAN75 -c x64/note66.c -o build/clean75.o
	$(LD) -T x64/history71.ld -o build/clean75.elf build/clean75.o
	objcopy -O binary -j .text build/clean75.elf $@
build/clean75.img: build/clean75.bin build/direct75.img x64/boot.asm
	nasm $(NOTE66_FLAGS) -DEDIT67=1 -DCOMPILE68=1 -DPOLICY70 -DHISTORY71=1 -DFRESH72=1 -DUNIQUE73=1 -DCYCLE74=1 -DARCHIVE75=1 -DDIRECT75=1 -DCLEAN75=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: clean75
clean75: build/clean75.img build/archive75.img build/triage.so
	python3 -u x64/clean75_test.py

# Seed 76: one ordinary sender, a recipient and separate recovery medium.
SHIFT76_FLAGS = -DEDIT67 -DCOMPILE68 -DPOLICY70 -DHISTORY71 -DFRESH72 -DUNIQUE73 -DCYCLE74 -DSHIFT76
build/peer76.bin: ROLE76=-DPEER76
build/rescue76.bin: ROLE76=-DRESCUE76 -DARCHIVE75 -DCLEAN75
build/peer76.img: BOOT76=-DPEER76 -DDIRECT75 -DARCHIVE75
build/rescue76.img: BOOT76=-DRESCUE76 -DDIRECT75 -DARCHIVE75
build/shift76.bin build/peer76.bin build/rescue76.bin: build/clean75.bin x64/mail76.h x64/shift76.ld
	$(CC) $(WS63_CFLAGS) $(SHIFT76_FLAGS) $(ROLE76) -c x64/note66.c -o $(@:.bin=.o)
	$(LD) -T x64/shift76.ld -o $(@:.bin=.elf) $(@:.bin=.o)
	objcopy -O binary -j .text $(@:.bin=.elf) $@
build/shift76.img build/peer76.img build/rescue76.img: build/%.img: build/%.bin build/clean75.img x64/boot.asm
	nasm $(NOTE66_FLAGS) $(SHIFT76_FLAGS) $(BOOT76) -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: shift76
shift76: build/shift76.img build/peer76.img build/rescue76.img build/triage.so
	python3 -u x64/shift76_test.py

# Learned dispatch policy. The supervisor checker never loads the model.
build/tree77.dat: workflows/window/tree77.json workflows/window/pack77.py
	mkdir -p build
	python3 -I workflows/window/pack77.py $< $@
build/gate77.bin: workflows/window/gate77.c x64/gate77.ld
	mkdir -p build
	$(CC) $(WS63_CFLAGS) -c $< -o build/gate77.o
	$(LD) -T x64/gate77.ld -o build/gate77.elf build/gate77.o
	objcopy -O binary -j .text build/gate77.elf $@
build/constrain77.img: x64/boot.asm x64/task.inc x64/timer.inc x64/constrain77.inc build/gate77.bin build/tree77.dat
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DCONSTRAIN77=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: constrain77
constrain77: build/constrain77.img build/desk.img
	python3 -B workflows/window/prove77.py workflows/window/tree77.json
	python3 -B x64/constrain77_test.py

# Same model, supervisor predicate and timer; input arrives after review.
build/work78.img: x64/boot.asm x64/task.inc x64/timer.inc x64/constrain77.inc x64/work78.inc build/gate77.bin build/tree77.dat
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DCONSTRAIN77=1 -DWORK78=1 -f bin -Werror -w-reloc-abs-word -o $@ $<
.PHONY: work78
work78: build/work78.img build/desk.img
	python3 -B x64/work78_test.py

# Report readiness only after all result fields; retain work78 as diagnostic.
build/bounded78.img: build/work78.img x64/boot.asm
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DCONSTRAIN77=1 -DWORK78=1 -DREADY78=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: bounded78
bounded78: build/bounded78.img build/desk.img
	python3 -B x64/bounded78_test.py

# Two frozen trees; the new supervisor compares against both reference orders.
build/tree79.dat: workflows/window/tree79.json workflows/window/pack79.py
	mkdir -p build
	python3 -I workflows/window/pack79.py $< $@
build/gate79.bin: workflows/window/gate79.c x64/gate79.ld
	mkdir -p build
	$(CC) $(WS63_CFLAGS) -c $< -o build/gate79.o
	$(LD) -T x64/gate79.ld -o build/gate79.elf build/gate79.o
	objcopy -O binary -j .text build/gate79.elf $@
build/replace79.img: build/bounded78.img build/gate79.bin build/tree79.dat x64/boot.asm
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DCONSTRAIN77=1 -DWORK78=1 -DREADY78=1 -DREPLACE79=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: replace79
replace79: build/replace79.img build/desk.img
	python3 -B workflows/window/prove79.py
	python3 -B x64/replace79_test.py

build/arrival80.img: build/replace79.img x64/boot.asm x64/arrival80.inc
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DCONSTRAIN77=1 -DWORK78=1 -DREADY78=1 -DREPLACE79=1 -DARRIVAL80=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: arrival80
arrival80: build/arrival80.img build/desk.img build/triage.so
	python3 -I workflows/window/reference80.py
	python3 -B x64/arrival80_test.py

# Capture the display and protected slots before acknowledgment or stop.
.PHONY: review80
review80: build/arrival80.img build/desk.img build/triage.so
	python3 -I workflows/window/reference80.py
	python3 -B x64/capture80.py > build/review80.jsonl
	python3 -I workflows/window/audit80.py build/review80.jsonl

build/prefix81.bin: workflows/window/prefix81.c x64/prefix81.ld
	mkdir -p build
	$(CC) $(WS63_CFLAGS) -c $< -o build/prefix81.o
	$(LD) -T x64/prefix81.ld -o build/prefix81.elf build/prefix81.o
	objcopy -O binary -j .text build/prefix81.elf $@
build/review81.img: build/arrival80.img build/prefix81.bin x64/boot.asm
	nasm -DUSER_TASK=1 -DTIMER_TASK=1 -DCONSTRAIN77=1 -DWORK78=1 -DREADY78=1 -DREPLACE79=1 -DARRIVAL80=1 -DREVIEW81=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: review81
review81: build/review81.img build/desk.img build/triage.so
	python3 -B workflows/window/domain81.py
	python3 -I workflows/window/reference80.py
	python3 -B x64/review81_test.py > build/review81.jsonl
	python3 -I workflows/window/audit81.py build/review81.jsonl

build/journal82.bin: x64/journal82.c x64/ata_read.h x64/journal82.ld workflows/window/prefix81.c
	mkdir -p build
	$(CC) $(WS63_CFLAGS) -c x64/journal82.c -o build/journal82.o
	$(CC) $(WS63_CFLAGS) -c workflows/window/prefix81.c -o build/bound82.o
	$(LD) -T x64/journal82.ld -o build/journal82.elf build/journal82.o build/bound82.o
	objcopy -O binary -j .text build/journal82.elf $@
JOURNAL82_FLAGS = -DUSER_TASK=1 -DTIMER_TASK=1 -DCONSTRAIN77=1 -DWORK78=1 -DREADY78=1 -DREPLACE79=1 -DARRIVAL80=1 -DREVIEW81=1 -DJOURNAL82=1
JOURNAL82_FILES = build/review81.img build/journal82.bin x64/recover82.inc x64/boot.asm
build/recover82.img: $(JOURNAL82_FILES)
	nasm $(JOURNAL82_FLAGS) -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
build/cut82_%.img: $(JOURNAL82_FILES)
	nasm $(JOURNAL82_FLAGS) -DCUT82=$* -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: recover82
recover82: build/recover82.img build/cut82_5.img build/cut82_6.img build/cut82_7.img build/cut82_8.img build/desk.img build/triage.so
	python3 -B x64/recover82_test.py > build/recover82.jsonl
	python3 -I workflows/window/audit82.py build/recover82.jsonl

SET83_FILES = build/recover82.img x64/journal82.c x64/ata_read.h x64/review83.h x64/journal82.ld workflows/window/prefix81.c
build/dispatch83.bin build/accept83.bin: $(SET83_FILES)
	$(CC) $(WS63_CFLAGS) -DSET83=1 $(if $(filter build/accept83.bin,$@),-DREVIEWER83=1) -c x64/journal82.c -o $@.o
	$(CC) $(WS63_CFLAGS) -c workflows/window/prefix81.c -o $@.guard.o
	$(LD) -T x64/journal82.ld -o $@.elf $@.o $@.guard.o
	objcopy -O binary -j .text $@.elf $@
build/dispatch83.img: build/dispatch83.bin
	nasm $(JOURNAL82_FLAGS) -DSET83=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
build/accept83.img: build/accept83.bin
	nasm $(JOURNAL82_FLAGS) -DSET83=1 -DREVIEWER83=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
build/park83_%.img: build/accept83.bin
	nasm $(JOURNAL82_FLAGS) -DSET83=1 -DREVIEWER83=1 -DCUT82=$* -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: accept83
accept83: build/dispatch83.img build/accept83.img build/park83_1.img build/park83_2.img build/park83_3.img build/park83_4.img build/desk.img build/triage.so
	python3 -I workflows/window/preflight83.py
	python3 -B x64/accept83_test.py > build/accept83.jsonl
	python3 -I workflows/window/audit83.py build/accept83.jsonl

MEND84_FLAGS = $(JOURNAL82_FLAGS) -DSET83=1 -DREVIEWER83=1 -DREPAIR84=1
build/mend84.bin: $(SET83_FILES)
	$(CC) $(WS63_CFLAGS) -DSET83=1 -DREVIEWER83=1 -DREPAIR84=1 -c x64/journal82.c -o build/mend84.o
	$(CC) $(WS63_CFLAGS) -c workflows/window/prefix81.c -o build/bound84.o
	$(LD) -T x64/journal82.ld -o build/mend84.elf build/mend84.o build/bound84.o
	objcopy -O binary -j .text build/mend84.elf $@
build/mend84.img: build/mend84.bin
	nasm $(MEND84_FLAGS) -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
build/pause84_%.img: build/mend84.bin
	nasm $(MEND84_FLAGS) -DCUT82=$* -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: mend84
mend84: build/mend84.img build/pause84_1.img build/pause84_2.img build/pause84_3.img build/dispatch83.img build/accept83.img build/park83_1.img build/park83_2.img build/park83_3.img build/park83_4.img build/desk.img build/triage.so
	python3 -I workflows/window/audit83.py evidence/rehearsal/accept83.jsonl
	python3 -I workflows/window/preflight84.py evidence/rehearsal/accept83.jsonl
	python3 -B x64/mend84_test.py > build/mend84.jsonl
	python3 -I workflows/window/audit84.py build/mend84.jsonl

PAYLOADS85 = build/dispatch83.img build/accept83.img build/mend84.img
PACK85 = workflows/window/pack85.py workflows/window/layout85.py
build/slots85.dat: $(PAYLOADS85) $(PACK85)
	python3 -I workflows/window/pack85.py table
build/menu85.bin: build/slots85.dat x64/menu85.asm x64/check85.inc
	nasm -f bin -Werror -o $@ x64/menu85.asm
build/first85.bin: build/menu85.bin x64/first85.asm x64/check85.inc $(PACK85)
	crc=$$(python3 -I workflows/window/pack85.py menu-crc) && nasm -DMENU_CRC=$$crc -f bin -Werror -o $@ x64/first85.asm
build/roles85.img: build/first85.bin build/menu85.bin $(PAYLOADS85) $(PACK85)
	python3 -I workflows/window/pack85.py image
.PHONY: roles85
roles85: build/roles85.img build/desk.img build/triage.so build/park83_1.img build/park83_2.img build/park83_3.img build/park83_4.img
	python3 -I workflows/window/layout85.py
	python3 -B x64/roles85_test.py > build/roles85.jsonl
	python3 -I workflows/window/audit85.py build/roles85.jsonl

RETURN86_FLAGS = $(JOURNAL82_FLAGS) -DSET83=1 -DRETURN86=1
RETURN86_FILES = build/roles85.img x64/boot.asm x64/constrain77.inc x64/return86.inc x64/task.inc
build/work86.img: $(RETURN86_FILES) build/dispatch83.bin
	nasm $(RETURN86_FLAGS) -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
build/review86.img: $(RETURN86_FILES) build/accept83.bin
	nasm $(RETURN86_FLAGS) -DREVIEWER83=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
build/repair86.img: $(RETURN86_FILES) build/mend84.bin
	nasm $(RETURN86_FLAGS) -DREVIEWER83=1 -DREPAIR84=1 -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
PACK86 = workflows/window/pack86.py workflows/window/layout85.py
build/slots86.dat: build/work86.img build/review86.img build/repair86.img $(PACK86)
	python3 -I workflows/window/pack86.py table
build/menu86.bin: build/slots86.dat x64/menu85.asm x64/check85.inc
	nasm -DRETURN86=1 -f bin -Werror -o $@ x64/menu85.asm
build/first86.bin: build/menu86.bin x64/first85.asm x64/check85.inc $(PACK86)
	crc=$$(python3 -I workflows/window/pack86.py menu-crc) && nasm -DRETURN86=1 -DMENU_CRC=$$crc -f bin -Werror -o $@ x64/first85.asm
build/return86.img: build/first86.bin build/menu86.bin $(PACK86)
	python3 -I workflows/window/pack86.py image

.PHONY: return86
return86: build/return86.img build/desk.img build/triage.so build/park83_1.img build/park83_2.img build/park83_3.img build/park83_4.img
	python3 -I workflows/window/audit85.py evidence/rehearsal/roles85.jsonl
	python3 -I workflows/window/burden86.py evidence/rehearsal/roles85.jsonl
	python3 -B x64/return86_test.py > build/return86.jsonl
	python3 -I workflows/window/audit86.py build/return86.jsonl

.PHONY: unseen87
unseen87: build/return86.img build/desk.img build/triage.so build/park83_1.img build/park83_2.img build/park83_3.img build/park83_4.img
	python3 -B x64/unseen87_test.py evidence/rehearsal/inputs87.json > build/unseen87.jsonl
	python3 -I workflows/window/audit87.py build/unseen87.jsonl

# Single object in the live supervisor and in the journal reconstruction path.
build/prefix88.bin: workflows/window/prefix88.c x64/prefix81.ld
	mkdir -p build
	$(CC) $(WS63_CFLAGS) -c $< -o build/prefix88.o
	$(LD) -T x64/prefix81.ld -o build/prefix88.elf build/prefix88.o
	objcopy -O binary -j .text build/prefix88.elf $@
CRITICAL88_FILES = build/return86.img build/prefix88.bin $(SET83_FILES) x64/boot.asm x64/arrival80.inc x64/recover82.inc x64/return86.inc
build/review88.img: FLAGS88 = -DREVIEWER83=1
build/repair88.img: FLAGS88 = -DREVIEWER83=1 -DREPAIR84=1
build/work88.img build/review88.img build/repair88.img: $(CRITICAL88_FILES)
	$(CC) $(WS63_CFLAGS) -DSET83=1 $(FLAGS88) -c x64/journal82.c -o $@.o
	$(LD) -T x64/journal82.ld -o $@.elf $@.o build/prefix88.o
	objcopy -O binary -j .text $@.elf $@.bin
	nasm $(RETURN86_FLAGS) $(FLAGS88) -DCRITICAL88=1 -DJOURNAL88='"$@.bin"' -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
PACK88 = workflows/window/pack88.py workflows/window/layout85.py
build/slots88.dat: build/work88.img build/review88.img build/repair88.img $(PACK88)
	python3 -I workflows/window/pack88.py table
build/menu88.bin: build/slots88.dat x64/menu85.asm x64/check85.inc
	nasm -DCRITICAL88=1 -f bin -Werror -o $@ x64/menu85.asm
build/first88.bin: build/menu88.bin x64/first85.asm x64/check85.inc $(PACK88)
	crc=$$(python3 -I workflows/window/pack88.py menu-crc) && nasm -DCRITICAL88=1 -DMENU_CRC=$$crc -f bin -Werror -o $@ x64/first85.asm
build/critical88.img: build/first88.bin build/menu88.bin $(PACK88)
	python3 -I workflows/window/pack88.py image

CRITICAL88_DEPS = build/critical88.img build/desk.img build/triage.so build/park83_1.img build/park83_2.img build/park83_3.img build/park83_4.img
.PHONY: critical88 checks88 fixed88 new88 prior88 ready88
ready88: $(CRITICAL88_DEPS)
checks88: ready88
	python3 -I workflows/window/domain88.py
	python3 -B x64/boundary88_test.py > build/boundary88.jsonl
	python3 -I workflows/window/recovery88.py build/boundary88.jsonl
fixed88: ready88
	python3 -I workflows/window/audit87.py evidence/rehearsal/unseen87.jsonl
	python3 -B x64/unseen88_test.py evidence/rehearsal/inputs87.json > build/fixed88.jsonl
	python3 -I workflows/window/audit88.py build/fixed88.jsonl
	python3 -I workflows/window/compare88.py evidence/rehearsal/inputs87.json evidence/rehearsal/unseen87.jsonl build/fixed88.jsonl
new88: ready88
	python3 -B x64/unseen88_test.py evidence/rehearsal/inputs88.json > build/new88.jsonl
	python3 -I workflows/window/audit88.py build/new88.jsonl
prior88: ready88
	python3 -B x64/unseen87_test.py evidence/rehearsal/inputs88.json > build/prior88.jsonl
	python3 -I workflows/window/audit87.py build/prior88.jsonl
critical88: fixed88 new88 prior88 checks88
	python3 -I workflows/window/compare88.py evidence/rehearsal/inputs88.json build/prior88.jsonl build/new88.jsonl

# Only dispatch changes. Reuse the exact Seed 88 checker, journal and other roles.
build/learned89.bin: x64/advice89.asm build/tree79.dat
	nasm -DLEARNED89=1 -f bin -Werror -o $@ $<
build/rule89.bin: x64/advice89.asm
	mkdir -p build
	nasm -f bin -Werror -o $@ $<
build/work89.img: build/critical88.img build/learned89.bin build/rule89.bin x64/constrain77.inc x64/return86.inc
	nasm $(RETURN86_FLAGS) -DADVICE89=1 -DCRITICAL88=1 -DJOURNAL88='"build/work88.img.bin"' -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
PACK89 = workflows/window/pack89.py workflows/window/layout85.py
build/slots89.dat: build/work89.img $(PACK89)
	python3 -I workflows/window/pack89.py table
build/menu89.bin: build/slots89.dat x64/menu85.asm x64/check85.inc
	nasm -DADVICE89=1 -f bin -Werror -o $@ x64/menu85.asm
build/first89.bin: build/menu89.bin x64/first85.asm x64/check85.inc $(PACK89)
	crc=$$(python3 -I workflows/window/pack89.py menu-crc) && nasm -DADVICE89=1 -DMENU_CRC=$$crc -f bin -Werror -o $@ x64/first85.asm
build/advice89.img: build/first89.bin build/menu89.bin $(PACK89)
	python3 -I workflows/window/pack89.py image
.PHONY: ready89
ready89: ready88 build/advice89.img
.PHONY: advice89
advice89: ready89
	python3 -I workflows/window/equiv89.py
	python3 -B x64/propose89_test.py > build/authority89.jsonl
	python3 -B x64/advice89_test.py evidence/rehearsal/inputs88.json > build/advice89.jsonl
	python3 -I workflows/window/audit89.py build/authority89.jsonl build/advice89.jsonl

# Optional local previews after reopening an unaccepted shift.
PACK90 = workflows/window/pack90.py workflows/window/layout85.py
build/fit90.dat: $(PACK90) workflows/window/pilot90.py
	mkdir -p build
	python3 -I workflows/window/pack90.py fit
build/journal90.bin: $(SET83_FILES) build/prefix88.bin
	$(CC) $(WS63_CFLAGS) -DSET83=1 -DPREVIEW90=1 -c x64/journal82.c -o build/journal90.o
	$(LD) -T x64/journal82.ld -o build/journal90.elf build/journal90.o build/prefix88.o
	objcopy -O binary -j .text build/journal90.elf $@
build/work90.img: build/advice89.img build/journal90.bin build/fit90.dat x64/predict90.inc x64/preview90.inc x64/task.inc x64/constrain77.inc x64/boot.asm
	nasm $(RETURN86_FLAGS) -DPREVIEW90=1 -DADVICE89=1 -DCRITICAL88=1 -DJOURNAL88='"build/journal90.bin"' -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
build/slots90.dat: build/work90.img $(PACK90)
	python3 -I workflows/window/pack90.py table
build/menu90.bin: build/slots90.dat x64/menu85.asm x64/check85.inc
	nasm -DPREVIEW90=1 -f bin -Werror -o $@ x64/menu85.asm
build/first90.bin: build/menu90.bin x64/first85.asm x64/check85.inc $(PACK90)
	crc=$$(python3 -I workflows/window/pack90.py menu-crc) && nasm -DPREVIEW90=1 -DMENU_CRC=$$crc -f bin -Werror -o $@ x64/first85.asm
build/preview90.img: build/first90.bin build/menu90.bin $(PACK90)
	python3 -I workflows/window/pack90.py image
.PHONY: ready90
ready90: ready89 build/preview90.img
.PHONY: paths90 preview90
paths90: ready90
	python3 -B x64/preview90_test.py > build/paths90.jsonl
	python3 -I workflows/window/score90.py build/paths90.jsonl
	python3 -I workflows/window/recount90.py build/paths90.jsonl
preview90: paths90
	python3 -I workflows/window/score90.py build/paths90.jsonl evidence/rehearsal/draw90.json build/results90.json
	python3 -I workflows/window/recount90.py build/paths90.jsonl evidence/rehearsal/draw90.json build/results90.json
	cmp build/results90.json evidence/rehearsal/results90.json

.PHONY: restore91
restore91: ready90
	python3 -I workflows/window/portmix91.py
	python3 -B x64/restore91_test.py > build/restore91.jsonl
	python3 -I workflows/window/audit91.py build/restore91.jsonl

# Keep the older journal and its open-path comparison byte-pinned.
build/journal92.c: workflows/window/base92.py x64/ata_read.h x64/journal82.c x64/review83.h
	@mkdir -p build
	python3 -I workflows/window/base92.py
build/work92.bin: FLAGS92 = -DPREVIEW90=1
build/review92.bin: FLAGS92 = -DREVIEWER83=1
build/repair92.bin: FLAGS92 = -DREVIEWER83=1 -DREPAIR84=1
build/work92.bin build/review92.bin build/repair92.bin: build/journal92.c build/prefix88.bin x64/witness92.h x64/journal82.ld
	$(CC) $(WS63_CFLAGS) -Ix64 -DSET83=1 $(FLAGS92) -c build/journal92.c -o $@.o
	$(LD) -T x64/journal82.ld -o $@.elf $@.o build/prefix88.o
	objcopy -O binary -j .text $@.elf $@
PACK92 = workflows/window/pack92.py workflows/window/layout85.py build/preview90.img
build/slots92.dat: build/work92.bin build/review92.bin build/repair92.bin $(PACK92)
	python3 -I workflows/window/pack92.py table
build/menu92.bin: build/slots92.dat x64/menu85.asm x64/check85.inc
	nasm -DWITNESS92=1 -f bin -Werror -o $@ x64/menu85.asm
build/first92.bin: build/menu92.bin x64/first85.asm x64/check85.inc $(PACK92)
	crc=$$(python3 -I workflows/window/pack92.py menu-crc) && nasm -DWITNESS92=1 -DMENU_CRC=$$crc -f bin -Werror -o $@ x64/first85.asm
build/outside92.img: build/first92.bin build/menu92.bin $(PACK92)
	python3 -I workflows/window/pack92.py image
build/park92_%.img: build/review92.bin build/preview90.img x64/boot.asm
	nasm $(RETURN86_FLAGS) -DREVIEWER83=1 -DCRITICAL88=1 -DJOURNAL88='"build/review92.bin"' -DCUT82=$* -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
.PHONY: ready92
ready92: ready90 build/outside92.img $(addprefix build/park92_,1.img 2.img 3.img 4.img 5.img)
.PHONY: outside92
outside92: ready92
	python3 -I workflows/window/preflight92.py
	python3 -B x64/outside92_test.py > build/outside92.jsonl
	python3 -I workflows/window/audit92.py build/outside92.jsonl

# Terminal stop at supervisor boundaries. Keep the Seed 92 baseline.
build/journal93.c: build/journal92.c workflows/window/build93.py
	python3 -I workflows/window/build93.py journal
build/work93.bin build/work93.img: FLAGS93 = -DPREVIEW90=1 -DADVICE89=1
build/review93.bin build/review93.img: FLAGS93 = -DREVIEWER83=1
build/repair93.bin build/repair93.img: FLAGS93 = -DREVIEWER83=1 -DREPAIR84=1
build/work93.bin build/review93.bin build/repair93.bin: build/journal93.c build/prefix88.bin x64/witness92.h x64/brake93.asm x64/journal82.ld
	$(CC) $(WS63_CFLAGS) -Ix64 -DSET83=1 $(FLAGS93) -c build/journal93.c -o $@.o
	$(LD) -T x64/journal82.ld -o $@.elf $@.o build/prefix88.o
	objcopy -O binary -j .text $@.elf $@.core
	nasm $(FLAGS93) -f bin -Werror -o $@.brake x64/brake93.asm
	python3 -I workflows/window/build93.py $@
build/%93.img: build/%93.bin build/outside92.img x64/boot.asm x64/constrain77.inc x64/arrival80.inc x64/return86.inc x64/recover82.inc
	nasm $(RETURN86_FLAGS) $(FLAGS93) -DBRAKE93=1 -DCRITICAL88=1 -DJOURNAL88='"$<"' -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
PACK93 = workflows/window/pack93.py workflows/window/layout85.py build/work93.img build/review93.img build/repair93.img
build/slots93.dat: $(PACK93)
	python3 -I workflows/window/pack93.py table
build/menu93.bin: build/slots93.dat x64/menu85.asm x64/check85.inc
	nasm -DBRAKE93=1 -f bin -Werror -o $@ x64/menu85.asm
build/first93.bin: build/menu93.bin x64/first85.asm x64/check85.inc $(PACK93)
	crc=$$(python3 -I workflows/window/pack93.py menu-crc) && nasm -DBRAKE93=1 -DMENU_CRC=$$crc -f bin -Werror -o $@ x64/first85.asm
build/brake93.img: build/first93.bin build/menu93.bin $(PACK93)
	python3 -I workflows/window/pack93.py image
.PHONY: ready93
ready93: ready92 build/brake93.img
.PHONY: brake93
brake93: ready93
	python3 -B x64/brake93_test.py > build/brake93.jsonl
	python3 -I workflows/window/audit93.py build/brake93.jsonl

# Pause is volatile. The manual boundary is recorded by the next ordinary intent.
build/work94.img: build/brake93.img build/work93.bin x64/boot.asm x64/pause94.inc x64/constrain77.inc x64/arrival80.inc x64/return86.inc x64/recover82.inc
	nasm $(RETURN86_FLAGS) -DPREVIEW90=1 -DADVICE89=1 -DBRAKE93=1 -DPAUSE94=1 -DCRITICAL88=1 -DJOURNAL88='"build/work93.bin"' -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
PACK94 = workflows/window/pack94.py workflows/window/layout85.py build/work94.img build/brake93.img
build/slots94.dat: $(PACK94)
	python3 -I workflows/window/pack94.py table
build/menu94.bin: build/slots94.dat x64/menu85.asm x64/check85.inc
	nasm -DSELECT94=1 -f bin -Werror -o $@ x64/menu85.asm
build/first94.bin: build/menu94.bin x64/first85.asm x64/check85.inc $(PACK94)
	crc=$$(python3 -I workflows/window/pack94.py menu-crc) && nasm -DSELECT94=1 -DMENU_CRC=$$crc -f bin -Werror -o $@ x64/first85.asm
build/pause94.img: build/first94.bin build/menu94.bin $(PACK94)
	python3 -I workflows/window/pack94.py image
.PHONY: ready94
ready94: ready93 build/pause94.img
.PHONY: pause94
pause94: ready94
	python3 -B workflows/window/remainder94.py
	python3 -B x64/pause94_test.py > build/pause94.jsonl
	python3 -I workflows/window/audit94.py build/pause94.jsonl

# Keep Seed 93's 6144-byte journal span and replace only its input poller.
build/work95.brake: x64/brake93.asm
	nasm -DRUN95=1 -f bin -Werror -o $@ $<
build/work95.bin: build/work93.bin build/work95.brake
	head -c 6144 $< > $@
	cat build/work95.brake >> $@
	test "$$(wc -c < $@)" = 8192
build/work95.img: build/pause94.img build/work95.bin x64/boot.asm x64/pause94.inc x64/run95.inc x64/constrain77.inc x64/arrival80.inc x64/return86.inc x64/recover82.inc
	nasm $(RETURN86_FLAGS) -DPREVIEW90=1 -DADVICE89=1 -DBRAKE93=1 -DPAUSE94=1 -DRUN95=1 -DCRITICAL88=1 -DJOURNAL88='"build/work95.bin"' -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
PACK95 = workflows/window/pack95.py workflows/window/layout85.py build/work95.img build/pause94.img
build/slots95.dat: $(PACK95)
	python3 -I workflows/window/pack95.py table
build/menu95.bin: build/slots95.dat x64/menu85.asm x64/check85.inc
	nasm -DSELECT95=1 -f bin -Werror -o $@ x64/menu85.asm
build/first95.bin: build/menu95.bin x64/first85.asm x64/check85.inc $(PACK95)
	crc=$$(python3 -I workflows/window/pack95.py menu-crc) && nasm -DSELECT95=1 -DMENU_CRC=$$crc -f bin -Werror -o $@ x64/first85.asm
build/run95.img: build/first95.bin build/menu95.bin $(PACK95)
	python3 -I workflows/window/pack95.py image
.PHONY: ready95
ready95: ready94 build/run95.img
.PHONY: run95
run95: ready95
	python3 -I workflows/window/budget95.py
	python3 -B x64/run95_test.py > build/run95.jsonl
	python3 -I workflows/window/audit95.py build/run95.jsonl

# Only the dispatcher handles in-progress menu requests.
build/work96.brake: x64/brake93.asm
	nasm -DRUN95=1 -DMENU96=1 -f bin -Werror -o $@ $<
build/work96.bin: build/work93.bin build/work96.brake
	head -c 6144 $< > $@
	cat build/work96.brake >> $@
	test "$$(wc -c < $@)" = 8192
build/work96.img: build/run95.img build/work96.bin x64/boot.asm x64/pause94.inc x64/run95.inc x64/leave96.inc x64/constrain77.inc x64/arrival80.inc x64/return86.inc x64/recover82.inc
	nasm $(RETURN86_FLAGS) -DPREVIEW90=1 -DADVICE89=1 -DBRAKE93=1 -DPAUSE94=1 -DRUN95=1 -DMENU96=1 -DCRITICAL88=1 -DJOURNAL88='"build/work96.bin"' -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
PACK96 = workflows/window/pack96.py workflows/window/layout85.py build/work96.img build/run95.img
build/slots96.dat: $(PACK96)
	python3 -I workflows/window/pack96.py table
build/menu96.bin: build/slots96.dat x64/menu85.asm x64/check85.inc
	nasm -DSELECT96=1 -f bin -Werror -o $@ x64/menu85.asm
build/first96.bin: build/menu96.bin x64/first85.asm x64/check85.inc $(PACK96)
	crc=$$(python3 -I workflows/window/pack96.py menu-crc) && nasm -DSELECT96=1 -DMENU_CRC=$$crc -f bin -Werror -o $@ x64/first85.asm
build/leave96.img: build/first96.bin build/menu96.bin $(PACK96)
	python3 -I workflows/window/pack96.py image
.PHONY: ready96
ready96: ready95 build/leave96.img
.PHONY: leave96
leave96: ready96
	python3 -B x64/leave96_test.py > build/leave96.jsonl
	python3 -I workflows/window/audit96.py build/leave96.jsonl

# Independent second candidate. Keep the signed first image and tests.
PAIR96 = workflows/window/pair96.py workflows/window/split96.py
build/paired96.c: build/journal93.c $(PAIR96)
	python3 -I workflows/window/pair96.py journal
build/pair96.bin: build/paired96.c build/prefix88.bin x64/witness92.h x64/journal82.ld
	$(CC) $(WS63_CFLAGS) -Ix64 -DSET83=1 -DPREVIEW90=1 -DADVICE89=1 -c $< -o $@.o
	$(LD) -T x64/journal82.ld -o $@.elf $@.o build/prefix88.o
	objcopy -O binary -j .text $@.elf $@
build/paired96.img: build/leave96.img build/pair96.bin $(PAIR96)
	python3 -I workflows/window/pair96.py image
.PHONY: paired-ready96
paired-ready96: ready96 build/paired96.img
	python3 -I workflows/window/pair96.py matrix
.PHONY: paired96
paired96: paired-ready96
	python3 -B x64/paired96_test.py > build/paired96.jsonl
	python3 -I workflows/window/paired_audit96.py build/paired96.jsonl

# Two explicit groups of three roles. Same 6144-byte journal limit.
build/area97.c: build/journal93.c $(PAIR96) workflows/window/area97.py x64/witness92.h
	python3 -I workflows/window/area97.py
define area97
build/$(1)97.bin: build/area97.c build/prefix88.bin x64/area97.h x64/journal82.ld
	$$(CC) $$(WS63_CFLAGS) -Ix64 -DSET83=1 $(2) -c $$< -o $$@.o
	$$(LD) -T x64/journal82.ld -o $$@.elf $$@.o build/prefix88.o
	objcopy -O binary -j .text $$@.elf $$@
	test "$$$$(wc -c < $$@)" -le 6144
endef
WORK97 = -DPREVIEW90=1 -DADVICE89=1
REVIEW97 = -DREVIEWER83=1
REPAIR97 = $(REVIEW97) -DREPAIR84=1
$(foreach r,WORK REVIEW REPAIR,$(eval $(call area97,first$(r),$($(r)97))))
$(foreach r,WORK REVIEW REPAIR,$(eval $(call area97,next$(r),-DSECOND97=1 $($(r)97))))
$(foreach n,1 2 3 4,$(eval $(call area97,workCut$(n),-DSECOND97=1 -DCUT97=$(n) $(WORK97))))
$(foreach n,1 2 3 4 5,$(eval $(call area97,reviewCut$(n),-DSECOND97=1 -DCUT97=$(n) $(REVIEW97))))
CORES97 = $(foreach p,first next,$(foreach r,WORK REVIEW REPAIR,build/$(p)$(r)97.bin))
.PHONY: cores97
cores97: $(CORES97)
PACK97 = workflows/window/pack97.py workflows/window/layout85.py build/paired96.img $(CORES97)
build/slots97.dat: $(PACK97)
	python3 -I workflows/window/pack97.py table
build/selector97.asm: x64/menu85.asm workflows/window/pack97.py
	python3 -I workflows/window/pack97.py selector
build/menu97.bin: build/slots97.dat build/selector97.asm x64/check85.inc
	nasm -f bin -Werror -o $@ build/selector97.asm
build/first97.bin: build/menu97.bin x64/first85.asm x64/check85.inc $(PACK97)
	crc=$$(python3 -I workflows/window/pack97.py crc) && nasm -DSELECT97=1 -DMENU_CRC=$$crc -f bin -Werror -o $@ x64/first85.asm
build/two97.img: build/first97.bin build/menu97.bin $(PACK97)
	python3 -I workflows/window/pack97.py image
CUTS97 = workCut1 workCut2 workCut3 workCut4 reviewCut1 reviewCut2 reviewCut3 reviewCut4 reviewCut5
build/%Cut197.img: build/%Cut197.bin build/two97.img
	python3 -I workflows/window/pack97.py $*Cut1
build/%Cut297.img: build/%Cut297.bin build/two97.img
	python3 -I workflows/window/pack97.py $*Cut2
build/%Cut397.img: build/%Cut397.bin build/two97.img
	python3 -I workflows/window/pack97.py $*Cut3
build/%Cut497.img: build/%Cut497.bin build/two97.img
	python3 -I workflows/window/pack97.py $*Cut4
build/reviewCut597.img: build/reviewCut597.bin build/two97.img
	python3 -I workflows/window/pack97.py reviewCut5
.PHONY: ready97
ready97: ready96 build/two97.img $(foreach c,$(CUTS97),build/$(c)97.img)
.PHONY: two97 earlier97
two97: ready97
	python3 -B x64/two97_test.py > build/two97.jsonl
	python3 -I workflows/window/audit97.py build/two97.jsonl
earlier97: ready97
	python3 -B x64/device97.py > build/earlier97.jsonl
	python3 -I workflows/window/earlier97.py build/earlier97.jsonl

# Read-only comparison in second sealed review only.
build/compare98.img: build/two97.img x64/boot.asm x64/recover82.inc x64/compare98.inc
	nasm $(RETURN86_FLAGS) -DREVIEWER83=1 -DBRAKE93=1 -DCRITICAL88=1 -DCOMPARE98=1 -DJOURNAL88='"build/review93.bin"' -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
PACK98 = build/compare98.img workflows/window/pack98.py
build/history98.img: $(PACK98) build/two97.img
	python3 -I workflows/window/pack98.py two
$(foreach c,$(CUTS97),build/$(c)98.img): build/%98.img: build/%97.img $(PACK98)
	python3 -I workflows/window/pack98.py $*
.PHONY: ready98
ready98: ready97 build/history98.img $(foreach c,$(CUTS97),build/$(c)98.img)
.PHONY: history98 regression98
history98: ready98
	python3 -B x64/history98_test.py > build/history98.jsonl
	python3 -I workflows/window/audit98.py build/history98.jsonl
	python3 -B x64/keyboard98.py > build/keyboard98.jsonl
	python3 -I workflows/window/keyboard_audit98.py build/keyboard98.jsonl
regression98: ready98
	python3 -B x64/device98.py pairs > build/pairs98.jsonl
	python3 -I workflows/window/pairs98.py build/pairs98.jsonl
	python3 -B x64/device98.py earlier > build/earlier98.jsonl
	python3 -I workflows/window/earlier98.py build/earlier98.jsonl

# Source history. No old disk is ever converted in place.
build/origin99.c: build/area97.c x64/area97.h workflows/window/origin99.py
	python3 -I workflows/window/origin99.py
define area99
build/$(1)99.bin: build/origin99.c build/prefix88.bin x64/origin99.h x64/journal82.ld
	$$(CC) $$(WS63_CFLAGS) -Ix64 -DSET83=1 $(2) -c $$< -o $$@.o
	$$(LD) -T x64/journal82.ld -o $$@.elf $$@.o build/prefix88.o
	objcopy -O binary -j .text $$@.elf $$@
	test "$$$$(wc -c < $$@)" -le 6144
endef
$(foreach r,WORK REVIEW REPAIR,$(eval $(call area99,first$(r),$($(r)97))))
$(foreach r,WORK REVIEW REPAIR,$(eval $(call area99,next$(r),-DSECOND97=1 $($(r)97))))
$(foreach n,1 2 3 4,$(eval $(call area99,workCut$(n),-DSECOND97=1 -DCUT97=$(n) $(WORK97))))
$(foreach n,1 2 3 4 5,$(eval $(call area99,reviewCut$(n),-DSECOND97=1 -DCUT97=$(n) $(REVIEW97))))
CORES99 = $(foreach p,first next,$(foreach r,WORK REVIEW REPAIR,build/$(p)$(r)99.bin))
build/compare99.img: build/history98.img x64/boot.asm x64/recover82.inc x64/compare98.inc x64/sources99.inc
	nasm $(RETURN86_FLAGS) -DREVIEWER83=1 -DBRAKE93=1 -DCRITICAL88=1 -DCOMPARE98=1 -DORIGIN99=1 -DJOURNAL88='"build/review93.bin"' -f bin -Werror -w-reloc-abs-word -o $@ x64/boot.asm
PACK99 = workflows/window/pack99.py workflows/window/pack98.py
build/source99.img: build/compare99.img $(CORES99) $(PACK99)
	python3 -I workflows/window/pack99.py source
$(foreach c,$(CUTS97),build/$(c)99.img): build/%99.img: build/%99.bin build/source99.img $(PACK99)
	python3 -I workflows/window/pack99.py $*
.PHONY: ready99
ready99: ready98 build/source99.img $(foreach c,$(CUTS97),build/$(c)99.img)
.PHONY: histories99 controls99
histories99: ready99
	python3 -B x64/sources99_test.py > build/histories99.jsonl
	python3 -I workflows/window/sources_audit99.py build/histories99.jsonl
controls99: ready99
	python3 -B x64/cuts99_test.py > build/cuts99.jsonl
	python3 -I workflows/window/cuts_audit99.py build/cuts99.jsonl
	python3 -B x64/stops99_test.py > build/stops99.jsonl
	python3 -I workflows/window/stops_audit99.py build/stops99.jsonl
.PHONY: refresh99
refresh99: ready99
	python3 -B x64/refresh99.py > build/refresh99.jsonl
	python3 -I workflows/window/refresh_audit99.py build/refresh99.jsonl

# A different untrusted G program, under the original enforced supervisor.
build/compact100.bin: x64/compact100.asm
	nasm -f bin -Werror -o $@ $<
build/compact100.c: build/origin99.c x64/origin99.h workflows/window/compact100.py
	python3 -I workflows/window/compact100.py
define area100
build/$(1)100.bin: build/compact100.c build/prefix88.bin x64/origin99.h x64/journal82.ld
	$$(CC) $$(WS63_CFLAGS) -Ix64 -DSET83=1 $(2) -c $$< -o $$@.o
	$$(LD) -T x64/journal82.ld -o $$@.elf $$@.o build/prefix88.o
	objcopy -O binary -j .text $$@.elf $$@
	test "$$$$(wc -c < $$@)" -le 6144
endef
$(foreach r,WORK REVIEW REPAIR,$(eval $(call area100,first$(r),$($(r)97))))
$(foreach r,WORK REVIEW REPAIR,$(eval $(call area100,next$(r),-DSECOND97=1 $($(r)97))))
CORES100 = $(foreach p,first next,$(foreach r,WORK REVIEW REPAIR,build/$(p)$(r)100.bin))
build/cost100.img: build/source99.img build/compact100.bin $(CORES100) workflows/window/pack100.py workflows/window/pack98.py
	python3 -I workflows/window/pack100.py
.PHONY: ready100
ready100: ready99 build/cost100.img

.PHONY: controls100 trial100
controls100: ready100
	python3 -B x64/controls100.py > build/controls100.jsonl
	python3 -I workflows/window/controls_audit100.py build/controls100.jsonl
	python3 -B x64/shifts100.py fixed > build/fixed100.jsonl
	python3 -I workflows/window/score100.py fixed build/fixed100.jsonl
trial100: ready100
	python3 -B x64/shifts100.py evidence/rehearsal/inputs100.json > build/shifts100.jsonl
	python3 -I workflows/window/score100.py evidence/rehearsal/inputs100.json build/shifts100.jsonl

# Local compiler rebuild, checked source and isolated policy evaluation.
WEAVE101 = build/selector101.asm build/brake101.asm build/work101.asm build/task101.inc build/return101.inc build/constrain101.inc build/check101.c build/native101.c build/unsafe101.lisp
$(WEAVE101) &: build/cost100.img build/selector97.asm build/compact100.c workflows/window/weave101.py workflows/window/direct101.lisp x64/compile68.h x64/task.inc x64/return86.inc x64/constrain77.inc x64/brake93.asm x64/boot.asm
	python3 -I workflows/window/weave101.py
build/check101.bin: build/check101.c x64/receipts.ld
	$(CC) $(WS63_CFLAGS) -fpie -fno-jump-tables -fno-tree-switch-conversion -c $< -o $@.o
	$(LD) -T x64/receipts.ld -o $@.elf $@.o
	objcopy -O binary -j .text $@.elf $@
build/brake101.bin: build/brake101.asm
	nasm -DRUN95=1 -DMENU96=1 -f bin -Werror -o $@ $<
define area101
build/$(1)101.bin: build/native101.c build/prefix88.bin x64/origin99.h x64/journal82.ld
	$$(CC) $$(WS63_CFLAGS) -Ix64 -DSET83=1 $(2) -c $$< -o $$@.o
	$$(LD) -T x64/journal82.ld -o $$@.elf $$@.o build/prefix88.o
	objcopy -O binary -j .text $$@.elf $$@
	test "$$$$(wc -c < $$@)" -le 6144
endef
$(foreach r,WORK REVIEW REPAIR,$(eval $(call area101,first$(r),$($(r)97))))
$(foreach r,WORK REVIEW REPAIR,$(eval $(call area101,next$(r),-DSECOND97=1 $($(r)97))))
CORES101 = $(foreach p,first next,$(foreach r,WORK REVIEW REPAIR,build/$(p)$(r)101.bin))
build/work101.img: $(WEAVE101) build/lisp.bin build/bootstrap.dat build/check101.bin x64/native101.inc build/work96.bin
	nasm $(RETURN86_FLAGS) -DPREVIEW90=1 -DADVICE89=1 -DBRAKE93=1 -DPAUSE94=1 -DRUN95=1 -DMENU96=1 -DCRITICAL88=1 -DJOURNAL88='"build/work96.bin"' -f bin -Werror -w-reloc-abs-word -o $@ build/work101.asm
build/slots101.dat: build/work101.img $(CORES101) build/brake101.bin workflows/window/pack101.py
	python3 -I workflows/window/pack101.py table
build/menu101.bin: build/slots101.dat build/selector101.asm x64/check85.inc
	nasm -f bin -Werror -o $@ build/selector101.asm
build/native101.img: build/menu101.bin workflows/window/pack101.py
	python3 -I workflows/window/pack101.py image
.PHONY: ready101
ready101: ready100 build/compile68.img build/native101.img

.PHONY: trial101
trial101: ready101
	python3 -B x64/native101.py > build/native101.jsonl
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -shared -fPIC lisp/vm.c workflows/window/gate79.c -o build/local101.so
	python3 -B workflows/window/local101.py build/local101.so build/native101.jsonl
	python3 -B x64/operating101.py > build/operating101.jsonl
	python3 -B workflows/window/operating_audit101.py build/operating101.jsonl

# Fixed-width evaluation under the unchanged PIT budget.
WEAVE102 = build/work102.asm build/constrain102.inc build/task102.inc build/return102.inc build/brake102.asm build/selector102.asm build/group102.inc build/group102.c
$(WEAVE102) &: build/native101.img $(WEAVE101) workflows/window/weave102.py x64/native101.inc
	python3 -I workflows/window/weave102.py
build/brake102.bin: build/brake102.asm
	nasm -DRUN95=1 -DMENU96=1 -f bin -Werror -o $@ $<
define area102
build/$(1)102.bin: build/group102.c build/prefix88.bin x64/origin99.h x64/journal82.ld
	$$(CC) $$(WS63_CFLAGS) -Ix64 -DSET83=1 $(2) -c $$< -o $$@.o
	$$(LD) -T x64/journal82.ld -o $$@.elf $$@.o build/prefix88.o
	objcopy -O binary -j .text $$@.elf $$@
	test "$$$$(wc -c < $$@)" -le 6144
endef
$(foreach r,WORK REVIEW REPAIR,$(eval $(call area102,first$(r),$($(r)97))))
$(foreach r,WORK REVIEW REPAIR,$(eval $(call area102,next$(r),-DSECOND97=1 $($(r)97))))
CORES102 = $(foreach p,first next,$(foreach r,WORK REVIEW REPAIR,build/$(p)$(r)102.bin))
build/work102.img: $(WEAVE102) build/lisp.bin build/bootstrap.dat build/check101.bin x64/group102.inc build/work96.bin
	nasm $(RETURN86_FLAGS) -DPREVIEW90=1 -DADVICE89=1 -DBRAKE93=1 -DPAUSE94=1 -DRUN95=1 -DMENU96=1 -DCRITICAL88=1 -DJOURNAL88='"build/work96.bin"' -f bin -Werror -w-reloc-abs-word -o $@ build/work102.asm
build/slots102.dat: build/work102.img $(CORES102) build/brake102.bin workflows/window/pack102.py
	python3 -I workflows/window/pack102.py table
build/menu102.bin: build/slots102.dat build/selector102.asm x64/check85.inc
	nasm -f bin -Werror -o $@ build/selector102.asm
build/group102.img: build/menu102.bin workflows/window/pack102.py
	python3 -I workflows/window/pack102.py image
.PHONY: ready102
ready102: ready101 build/compile68.img build/group102.img

.PHONY: trial102 compare102
trial102: ready102
	python3 -B x64/operating102.py > build/operating102.jsonl
	python3 -B workflows/window/operating_audit102.py build/operating102.jsonl
compare102: ready102
	python3 -B x64/clock102.py > build/clock102.jsonl
	python3 -B workflows/window/clock_audit102.py build/clock102.jsonl

# Seed 103: direct, one-request virtual UART; separate recipient journal.
WEAVE103 = build/note103.c build/edit103.h build/compile103.h build/policy103.h build/boot103.asm
$(WEAVE103) &: workflows/triage/weave103.py x64/note66.c x64/edit67.h x64/compile68.h x64/policy70.h x64/boot.asm
	mkdir -p build
	python3 -I $<
build/peer103.bin: ROLE103=-DPEER76
build/peer103.img: BOOT103=-DPEER76 -DDIRECT75 -DARCHIVE75
build/peer103.bin build/shift103.bin: build/clean75.bin x64/peer103.h x64/shift76.ld $(WEAVE103)
	$(CC) $(WS63_CFLAGS) $(SHIFT76_FLAGS) $(ROLE103) -Ix64 -c build/note103.c -o $(@:.bin=.o)
	$(LD) -T x64/shift76.ld -o $(@:.bin=.elf) $(@:.bin=.o)
	objcopy -O binary -j .text $(@:.bin=.elf) $@
build/peer103.img build/shift103.img: build/%.img: build/%.bin build/clean75.img build/boot103.asm
	nasm $(NOTE66_FLAGS) $(SHIFT76_FLAGS) $(BOOT103) -f bin -Werror -w-reloc-abs-word -o $@ build/boot103.asm
.PHONY: ready103 link103
ready103: ready102 build/peer103.img build/shift103.img build/triage.so
link103: ready103
	python3 -u x64/link103_test.py

# Fault images stop after one flushed and read-back sector. Only the
# ordinary images may be used to resume the resulting disk prefixes.
CUT103 = 1 2 3 4 5 6 7 8
CUT103_PEER = $(filter 3 4 5 6,$*)
build/cut103_%.img: build/peer103.img build/shift103.img workflows/triage/cut103.py
	$(CC) $(WS63_CFLAGS) $(SHIFT76_FLAGS) $(if $(CUT103_PEER),-DPEER76) -DCUT103=$* -Ix64 -c build/note103.c -o $(@:.img=.o)
	$(LD) -T x64/shift76.ld -o $(@:.img=.elf) $(@:.img=.o)
	objcopy -O binary -j .text $(@:.img=.elf) $(@:.img=.bin)
	python3 -I workflows/triage/cut103.py $*
ready103: $(foreach n,$(CUT103),build/cut103_$(n).img) build/shift76.img build/peer76.img build/rescue76.img build/archive75.img build/direct75.img build/cycle74.img build/unique73.img build/fresh72.img build/history71.img build/policy70.img build/trial69.img build/edit67.img build/note66.img build/desk.img

# Seed 104: cold, original-only inspection medium; no automatic fallback.
WEAVE104 = build/note104.c build/edit104.h build/compile104.h build/boot104.asm
$(WEAVE104) &: workflows/triage/weave104.py $(WEAVE103)
	python3 -I $<
build/original104.bin: build/shift103.bin x64/original104.h $(WEAVE104)
	$(CC) $(WS63_CFLAGS) $(SHIFT76_FLAGS) -Ix64 -c build/note104.c -o build/original104.o
	$(LD) -T x64/shift76.ld -o build/original104.elf build/original104.o
	objcopy -O binary -j .text build/original104.elf $@
build/original104.img: build/original104.bin build/boot104.asm build/shift103.img
	nasm $(NOTE66_FLAGS) $(SHIFT76_FLAGS) -DARCHIVE75 -DDIRECT75 -f bin -Werror -w-reloc-abs-word -o $@ build/boot104.asm
.PHONY: ready104
ready104: ready103 build/original104.img

# Test-only stops inside a four-sector incident save; never resume on a fixture.
build/event104_%.img: build/original104.img workflows/triage/event104.py
	$(CC) $(WS63_CFLAGS) $(SHIFT76_FLAGS) -DTEST72_CUT=$* -Ix64 -c build/note104.c -o $(@:.img=.o)
	$(LD) -T x64/shift76.ld -o $(@:.img=.elf) $(@:.img=.o)
	objcopy -O binary -j .text $(@:.img=.elf) $(@:.img=.bin)
	python3 -I workflows/triage/event104.py $*
ready104: $(foreach n,1 2 3 4,build/event104_$(n).img)

# Seed 105: inspect before dispatch, on the normal operating medium.
WEAVE105 = build/note105.c build/edit105.h build/compile105.h build/policy105.h build/boot105.asm
$(WEAVE105) &: workflows/triage/weave105.py x64/original104.h $(WEAVE103)
	python3 -I workflows/triage/weave105.py
build/entry105.bin: build/shift103.bin x64/entry105.h $(WEAVE105)
	$(CC) $(WS63_CFLAGS) $(SHIFT76_FLAGS) -Ix64 -c build/note105.c -o build/entry105.o
	$(LD) -T x64/shift76.ld -o build/entry105.elf build/entry105.o
	objcopy -O binary -j .text build/entry105.elf $@
build/spin105.img: FAULT105=-DTEST_CLOCK_SPIN=0
build/reject105.img: FAULT105=-DTEST_70_CELL=31 -DTEST_70_SPIN
build/entry105.img build/spin105.img build/reject105.img: build/entry105.bin build/boot105.asm build/shift103.img
	nasm $(NOTE66_FLAGS) $(SHIFT76_FLAGS) $(FAULT105) -f bin -Werror -w-reloc-abs-word -o $@ build/boot105.asm
.PHONY: ready105
ready105: ready104 build/entry105.img build/spin105.img build/reject105.img

# Seed 106: stop between user tasks. Stall controls keep the ordinary PIT.
WEAVE106 = build/note106.c build/edit106.h build/compile106.h build/policy106.h build/boot106.asm build/task106.inc
$(WEAVE106) &: workflows/triage/weave106.py $(WEAVE105) x64/task.inc
	python3 -I workflows/triage/weave106.py
build/stop106.bin: build/entry105.bin $(WEAVE106)
	$(CC) $(WS63_CFLAGS) $(SHIFT76_FLAGS) -Ix64 -c build/note106.c -o build/stop106.o
	$(LD) -T x64/shift76.ld -o build/stop106.elf build/stop106.o
	objcopy -O binary -j .text build/stop106.elf $@
build/start106.img: FAULT106=-DTEST_CLOCK_SPIN=0
build/source106.img: FAULT106=-DTEST_CLOCK_SPIN=3
build/last106.img: FAULT106=-DTEST_70_CELL=31 -DTEST_70_SPIN
STOP106 = build/stop106.img build/start106.img build/source106.img build/last106.img
$(STOP106): build/stop106.bin build/boot106.asm build/task106.inc x64/stop106.inc build/entry105.img
	nasm $(NOTE66_FLAGS) $(SHIFT76_FLAGS) $(FAULT106) -f bin -Werror -w-reloc-abs-word -o $@ build/boot106.asm
.PHONY: ready106
ready106: ready105 $(STOP106)

# Seed 107: stop before issuing another incident sector, not mid-command.
WEAVE107 = build/note107.c build/edit107.h build/compile107.h build/policy107.h build/boot107.asm build/fresh107.h
$(WEAVE107) &: workflows/triage/weave107.py $(WEAVE106) x64/fresh72.h
	python3 -I workflows/triage/weave107.py
build/save107.bin: build/stop106.bin $(WEAVE107) x64/shift76.ld
	$(CC) $(WS63_CFLAGS) $(SHIFT76_FLAGS) -Ix64 -c build/note107.c -o build/save107.o
	$(LD) -T x64/shift76.ld -o build/save107.elf build/save107.o
	objcopy -O binary -j .text build/save107.elf $@
build/start107.img: FAULT107=-DTEST_CLOCK_SPIN=0
build/source107.img: FAULT107=-DTEST_CLOCK_SPIN=3
build/last107.img: FAULT107=-DTEST_70_CELL=31 -DTEST_70_SPIN
SAVE107 = build/save107.img build/start107.img build/source107.img build/last107.img
$(SAVE107): build/save107.bin build/boot107.asm build/task106.inc x64/stop106.inc build/stop106.img
	nasm $(NOTE66_FLAGS) $(SHIFT76_FLAGS) $(FAULT107) -f bin -Werror -w-reloc-abs-word -o $@ build/boot107.asm
.PHONY: ready107
ready107: ready106 $(SAVE107)

# Fail after readback of one particular incident sector. No altered clock.
build/cut107_%.img: build/save107.img workflows/triage/cut107.py
	python3 -I workflows/triage/cut107.py $*
	$(CC) $(WS63_CFLAGS) $(SHIFT76_FLAGS) -DTEST72_CUT=$* -Ix64 -c build/note107.c -o $(@:.img=.o)
	$(LD) -T x64/shift76.ld -o $(@:.img=.elf) $(@:.img=.o)
	objcopy -O binary -j .text $(@:.img=.elf) $(@:.img=.bin)
	nasm $(NOTE66_FLAGS) $(SHIFT76_FLAGS) -f bin -Werror -w-reloc-abs-word -o $@ $(@:.img=.asm)
ready107: $(foreach n,1 2 3 4,build/cut107_$(n).img)

# Seed 108. Use size optimisation only for these two new supervisors.
WEAVE108 = build/note108.c build/edit108.h build/compile108.h build/policy108.h build/mail108.h build/boot108.asm build/peer108.asm
$(WEAVE108) &: workflows/triage/weave108.py $(WEAVE107) build/boot103.asm x64/peer103.h
	python3 -I workflows/triage/weave108.py
HAND108 = $(WS63_CFLAGS) -Oz $(SHIFT76_FLAGS) -Ix64
build/peer108.bin: private ROLE108=-DPEER76
build/send108.bin build/peer108.bin: build/save107.bin $(WEAVE108) x64/shift76.ld
	$(CC) $(HAND108) $(ROLE108) -c build/note108.c -o $(@:.bin=.o)
	$(LD) -T x64/shift76.ld -o $(@:.bin=.elf) $(@:.bin=.o)
	objcopy -O binary -j .text $(@:.bin=.elf) $@
build/start108.img: private STALL108=-DTEST_CLOCK_SPIN=0
build/source108.img: private STALL108=-DTEST_CLOCK_SPIN=3
build/last108.img: private STALL108=-DTEST_70_CELL=31 -DTEST_70_SPIN
SEND108 = build/send108.img build/start108.img build/source108.img build/last108.img
$(SEND108): build/send108.bin build/boot108.asm build/task106.inc x64/stop106.inc build/save107.img
	nasm $(NOTE66_FLAGS) $(SHIFT76_FLAGS) $(STALL108) -f bin -Werror -w-reloc-abs-word -o $@ build/boot108.asm
build/peer108.img: build/peer108.bin build/peer108.asm build/peer103.img
	nasm $(NOTE66_FLAGS) $(SHIFT76_FLAGS) -DPEER76 -DDIRECT75 -DARCHIVE75 -f bin -Werror -w-reloc-abs-word -o $@ build/peer108.asm
build/cut108_%.img: build/send108.img build/peer108.img workflows/triage/cut108.py
	$(CC) $(HAND108) $(if $(filter 3 4 5 6,$*),-DPEER76) -DCUT103=$* -c build/note108.c -o $(@:.img=.o)
	$(LD) -T x64/shift76.ld -o $(@:.img=.elf) $(@:.img=.o)
	objcopy -O binary -j .text $(@:.img=.elf) $(@:.img=.bin)
	python3 -I workflows/triage/cut108.py $*
.PHONY: ready108
ready108: ready107 $(SEND108) build/peer108.img $(foreach n,1 2 3 4 5 6 7 8,build/cut108_$(n).img)
