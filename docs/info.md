<!---

This file is used to generate your project datasheet. Please fill in the information below and delete any unused
sections.

You can also include images in this folder and reference them in the markdown. Each image must be less than
512 kb in size, and the combined size of all images must be less than 1 MB.
-->

## How it works

The design generates three independent PWM signals. The duty cycle, the frequency, and the enable and polarity of
each channel are set from a microcontroller over SPI.

The design has two parts:

- **Interface and configuration:** a synchronizer brings SCK, MOSI and CS_N into the chip clock domain, using two
  flip-flops per signal, and detects the SCK edges. The SPI slave turns each 16-bit frame into a read or write
  command, and the register bank stores the configuration.
- **PWM core:** a 16-bit prescaler sets the length of each PWM step. An 8-bit counter runs from 0 to 255, advancing
  one step per prescaler tick. Each channel drives its output high while the counter is below its duty value.

### SPI protocol

SPI mode 0 (CPOL = 0, CPHA = 0), MSB first, 16-bit frames with CS_N held low for the whole frame:

| Byte | Bits | Meaning |
|------|------|---------|
| 1 | 7 | 1 = write, 0 = read |
| 1 | 6-0 | Register address |
| 2 | 7-0 | Write: data to store. Read: the register value is shifted out on MISO |

SCK must be at most `clk / 8` (1.25 MHz with the 10 MHz clock). MISO is 0 while CS_N is high.

### Register map

All registers are 0 after reset, except ID.

| Addr | Name    | Description |
|------|---------|-------------|
| 0x00 | CTRL    | Bits 0-2: enable channel 0-2 · Bits 3-5: invert channel 0-2 · Bit 6: unused · Bit 7: enable prescaler |
| 0x01 | PRESC_L | Prescaler, low byte |
| 0x02 | PRESC_H | Prescaler, high byte |
| 0x03 | DUTY0   | Channel 0 duty cycle (0-255) |
| 0x04 | DUTY1   | Channel 1 duty cycle (0-255) |
| 0x05 | DUTY2   | Channel 2 duty cycle (0-255) |
| 0x06 | ID      | Read only, always 0xA5 |

Unused addresses (0x07-0x7F) read as 0 and ignore writes.

### PWM behaviour

- **Frequency:** `f_PWM = clk / ((PRESC + 1) × 256)`, where `PRESC = {PRESC_H, PRESC_L}`. With the 10 MHz clock
  this ranges from about 39 kHz (PRESC = 0) down to about 0.6 Hz (PRESC = 65535).
- **Duty cycle:** the output is high for `DUTY / 256` of the period. DUTY = 0 keeps it low and DUTY = 255 gives
  255/256.
- **Glitch-free updates:** a new DUTY value only takes effect at the start of the next period, so changing it never
  produces a truncated pulse. The outputs are registered.
- **Polarity:** setting the invert bit swaps high and low on that channel.
- **Channel enable:** a disabled channel holds its idle level. That level is 0, or 1 if the channel is inverted.
- **Prescaler enable (CTRL bit 7):** while it is 0, the prescaler and the counter stop, which freezes the PWM. This
  is the state after reset. When it is set to 1, the prescaler starts counting from 0.
- **Period pulse:** `uo[4]` (PERIOD_END) gives a one-clock pulse at the end of every PWM period. It is useful as a
  trigger for an oscilloscope or for synchronising the microcontroller.

## How to test

1. Connect a microcontroller as the SPI master: SCK to `ui[0]`, MOSI to `ui[1]`, CS_N to `ui[2]` and MISO to
   `uo[3]`. Use SPI mode 0 with SCK at 1 MHz or less, and a 10 MHz clock.
2. Reset the design and read the ID register by sending `0x06 0x00`. The second byte returned on MISO must be
   `0xA5`.
3. Configure the PWM. Bit 7 of the first byte selects a write, so add `0x80` to the address:
   - `0x81 0x00` and `0x82 0x00`: PRESC = 0, the fastest setting (about 39 kHz).
   - `0x83 0x40`, `0x84 0x80` and `0x85 0xC0`: DUTY0 = 25 %, DUTY1 = 50 % and DUTY2 = 75 %.
   - `0x80 0x87`, written last: enables the three channels and the prescaler.
4. Check the three PWM signals on `uo[0]`-`uo[2]` with an oscilloscope or logic analyser, and the period pulse on
   `uo[4]`. Read back any register with its address and bit 7 = 0, for example `0x03 0x00` returns DUTY0.
5. Optionally:
   - Write `0x80 0xBF` to invert all channels.
   - Write `0x80 0x07` to stop the prescaler and freeze the outputs.
   - Raise PRESC to lower the frequency until an LED visibly blinks.

## External hardware

- A microcontroller acting as the SPI master, such as the RP2040 on the Tiny Tapeout demo board.
- An oscilloscope or logic analyser to view the PWM outputs.
- Optionally, LEDs, servos or motor drivers on the PWM outputs.
