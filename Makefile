.PHONY: test
build/seed.img: seed.asm guard.inc screen.inc
	mkdir -p build
	nasm -f bin -Werror -w-reloc-abs-word -o $@ $<
test: build/seed.img
	python3 test.py
