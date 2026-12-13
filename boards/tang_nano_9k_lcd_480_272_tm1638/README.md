# Tang Nano 9K: connecting a sound module

Tang Nano 9K has no sound DAC and no audio amplifier on the board. The labs send
I2S sound to an external module. This guide covers all `tang_nano_9k_*` LCD and
HDMI configurations.

## Choosing a module

| What you listen with | Module | Why |
| --- | --- | --- |
| Headphones | **WeAct PCM5100A** (I2S Earphone Module) | Has a headphone amplifier, HT97226, 160 mW into 32 Ω at 5 V |
| Bare 4-8 Ω speaker | **MAX98357** | Has a speaker amplifier |
| Powered speakers | GY-PCM5102 | Line output only, for loads of 1 kΩ or more. **Too quiet for headphones or a bare speaker** |

All three modules accept the same I2S signals.

## Wiring

Disconnect USB before changing the wires.

| WeAct PCM5100A | GY-PCM5102 | MAX98357 | LCD configurations | HDMI configurations |
| --- | --- | --- | --- | --- |
| VCC | VIN | VIN | **5V** | **5V** |
| GND | GND | GND | GND | GND |
| BCK | BCK | BCLK | 28 | 34 |
| DIN | DIN | DIN | 29 | 35 |
| WS | LCK | LRC | 30 | 40 |
| MC | SCK | - | GND | GND |
| SD: leave open | - | SD, GAIN: leave open | - | - |

* `SD` on these modules means "shutdown". It is not a data signal.
* GY-PCM5102 boards differ. Use 5V only for a pin marked VIN or 5V, never for a pin marked 3V3.
* `tang_nano_9k_setup.png` shows the old sound pins 76, 77, 48 and 49. They are
  the user GPIO now, so follow the table above.

## Can 5V damage the FPGA?

Not when 5V goes only to the module's VCC / VIN. The WeAct module makes 3.3 V for
its DAC with its own regulator, and BCK, DIN and WS are inputs of the DAC, so no
5 V reaches the FPGA through them.

**5V connected directly to an FPGA pin can damage the FPGA.** Its inputs allow 3.6 V at most.

* On the header the 5V pin is **between FPGA pins 70 and 48**. Check the 5V wire before connecting USB.
* Keep TM1638 and the INMP441 microphone on **3V3**. TM1638 pulls its data line up
  to its own supply voltage, so a TM1638 on 5V puts 5 V on an FPGA pin.
* The 5V pin is connected to the USB power. Do not short it to GND, and do not
  connect another power supply to it while USB is connected.

## Is an external voltage regulator necessary?

No. The 5V pin is enough, and the WeAct module already has a 3.3 V regulator.

If you still want a separate supply, for example a battery:

* Use a regulator with a **5 V** output and connect it to the module's VCC, not to the 5V pin of Tang Nano 9K.
* Connect the grounds of the regulator, the module and Tang Nano 9K together.
* Do not exceed 6 V at VCC of the WeAct module, the limit of its amplifier.
* A 3.3 V regulator is a poor choice. The amplifier power drops to about 70 mW,
  the louder sounds get distorted, and the module's own regulator has no headroom.

## Volume

**Protect your hearing.** The music labs generate sound close to the maximum level.
With the WeAct module this is about 100 mW in 32 Ω headphones, which is dangerously loud.

Before using headphones, uncomment this line in `board_specific_top.sv`:

```systemverilog
`define SOUND_ATTENUATION_SHIFT 4
```

| Shift | Volume | Approximate power, 32 Ω, WeAct module |
| --- | --- | --- |
| 4 | -24 dB, about the same as GY-PCM5102 without the setting | 0.4 mW |
| 3 | -18 dB | 1.7 mW |
| 2 | -12 dB | 7 mW |
| 1 | -6 dB | 27 mW |
| not defined | 0 dB | 109 mW |

Start with 4, with the headphones off your ears, and decrease the number one step at
a time. The power values are calculated, not measured.

The setting is in these files, shared by the other configurations:

* All LCD configurations: `tang_nano_9k_lcd_480_272_tm1638/board_specific_top.sv`
* `tang_nano_9k_hdmi_tm1638`, also used by `tang_nano_9k_hdmi_no_tm1638`
* `tang_nano_9k_50mhz_hdmi_tm1638`, also used by `tang_nano_9k_50mhz_hdmi_no_tm1638`
* `tang_nano_9k_hdmi_no_ip_tm1638`

To check the sound, run `labs/3_music/3_3_note_synthesizer`.

## References

* [Tang Nano 9K schematic](https://dl.sipeed.com/fileList/TANG/Nano%209K/2_Schematic/Tang_Nano_9k_3672_Schematic.pdf)
* [WeAct module schematic and datasheets](https://github.com/WeActStudio/WeActStudio.I2SEarphoneModuleV1)
* [Gowin GW1NR datasheet, DS117](https://www.gowinsemi.com/en/document/main/database/1781/)
