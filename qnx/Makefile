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

web: dist/audio.html dist/iphone.html dist/casos.html

dist/casos.html: measure.js iphone/tone.js casos.html examples.json inspection.js scene/view.js

dist/audio.wasm: audio.c audio.h | dist
	$(ZIG) cc -target wasm32-freestanding -Oz -nostdlib -Wl,--no-entry -Wl,--export=buffer -Wl,--export=inspect -Wl,--export=peaks -Wl,--export-memory audio.c -o $@

dist/iphone.html: measure.js iphone/index.html iphone/app.js iphone/tone.js iphone/capture.js
dist/audio.html: index.html

dist/%.html: classifier.js model.json build.py dist/audio.wasm
	python3 build.py $*

.PHONY: demo
demo: web dist/axia
	python3 scene/demo.py "$(SAMPLES)"
