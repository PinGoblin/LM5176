# Desktop tests for the Arduino library: make -C arduino/test
CXX ?= g++
CXXFLAGS = -std=gnu++11 -Wall -Wextra -Werror -Imock -I../PinGoblin_LM5176/src -g -fsanitize=address,undefined
SRC = test_lm5176.cpp mock/mock.cpp ../PinGoblin_LM5176/src/PinGoblin_LM5176.cpp

test: build/test_lm5176
	./build/test_lm5176

build/test_lm5176: $(SRC) mock/Arduino.h mock/Wire.h ../PinGoblin_LM5176/src/PinGoblin_LM5176.h
	mkdir -p build
	$(CXX) $(CXXFLAGS) -o $@ $(SRC)

clean:
	rm -rf build

.PHONY: test clean
