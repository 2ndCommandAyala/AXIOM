.PHONY: test
build/seed.img: seed.asm
	mkdir -p build
	nasm -f bin -Werror -w-reloc-abs-word -o $@ $<
test: build/seed.img
	python3 test.py
