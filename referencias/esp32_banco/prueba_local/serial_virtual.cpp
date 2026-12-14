#include "Arduino.h"
#include <chrono>
#include <cstdlib>
#include <sys/ioctl.h>
#include <unistd.h>

PuertoVirtual Serial;
ChipVirtual ESP;
int master;
const auto inicio = std::chrono::steady_clock::now();

uint32_t millis() {
  using namespace std::chrono;
  return duration_cast<milliseconds>(steady_clock::now() - inicio).count();
}

void PuertoVirtual::begin(unsigned long) {}

int PuertoVirtual::available() {
  int bytes = 0;
  return ioctl(master, FIONREAD, &bytes) < 0 ? 0 : bytes;
}

int PuertoVirtual::read() {
  uint8_t byte;
  return ::read(master, &byte, 1) == 1 ? byte : -1;
}

size_t PuertoVirtual::write(const uint8_t *datos, size_t n) {
  return ::write(master, datos, n);
}

void setup();
void loop();

int main(int argc, char **argv) {
  if (argc != 2) return 2;
  master = std::atoi(argv[1]);
  setup();
  while (true) {
    loop();
    usleep(1000);
  }
}
