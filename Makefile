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
