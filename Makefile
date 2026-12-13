CC = gcc
CFLAGS = -I/usr/include/freetype2 -O2 -g -Wall -Wno-unused-function -no-pie -Iinclude
LDFLAGS = -no-pie -ldl -lm -lsqlite3 -lpng -lz -lfreetype -Wl,-Ttext-segment=0x2000000

TARGET = minwin_loader
SRC = src/loader/loader.c

all: $(TARGET)

$(TARGET): $(SRC) include/pe.h
	$(CC) $(CFLAGS) -o $@ $(SRC) $(LDFLAGS)

clean:
	rm -f $(TARGET)

.PHONY: all clean
