TARGET ?= gcc_ntox86_64
ZIG ?= zig
CFLAGS ?= -O2 -Wall -Wextra -std=c11

.PHONY: test qnx web
test: dist/axia
	python3 test.py

dist:
	mkdir -p dist

dist/axia: cli.c audio.c audio.h | dist
	$(CC) $(CFLAGS) cli.c audio.c -o $@

qnx: | dist
	qcc -V$(TARGET) -std=gnu11 -Wall -O2 cli.c audio.c service.c -o dist/axia-qnx

web: dist/audio.html

dist/audio.wasm: audio.c audio.h | dist
	$(ZIG) cc -target wasm32-freestanding -Oz -nostdlib -Wl,--no-entry -Wl,--export=buffer -Wl,--export=inspect -Wl,--export=peaks -Wl,--export-memory audio.c -o $@

dist/audio.html: index.html dist/audio.wasm
	python3 -c 'import base64,pathlib as p; print(p.Path("index.html").read_text().replace("WASM_BASE64",base64.b64encode(p.Path("dist/audio.wasm").read_bytes()).decode()))' > $@
