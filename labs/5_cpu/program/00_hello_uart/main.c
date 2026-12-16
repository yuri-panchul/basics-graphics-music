#include <stdint.h>

#define UART_CTRL_REG          (*(volatile uint16_t *)0xFFFF000CUL)
#define UART_DATA_STATUS_REG   (*(volatile uint16_t *)0xFFFF000EUL)

#define UART_STATUS_BUFR_EMPTY (1U << 11)
#define UART_CTRL_S_RESET      (1U << 3)

#define CLK_FREQ_HZ            27000000UL
#define UART_BAUD_RATE         9600UL
#define UART_OVERSAMPLE        16UL
#define UART_DIV_RATE          (CLK_FREQ_HZ / (UART_BAUD_RATE * UART_OVERSAMPLE))

static void uart_init(void)
{
    uint16_t div_cfg = (uint16_t)(UART_DIV_RATE << 4);

    UART_CTRL_REG = div_cfg | UART_CTRL_S_RESET;
    UART_CTRL_REG = div_cfg;
}

static void uart_putc(char c)
{
    while ((UART_DATA_STATUS_REG & UART_STATUS_BUFR_EMPTY) == 0)
        ;
    UART_DATA_STATUS_REG = (uint16_t)(uint8_t)c;
}

static void uart_puts(const char *str)
{
    while (*str != '\0') {
        uart_putc(*str++);
    }
}

static void uart_clear_screen(void)
{
    uart_puts("\033[2J\033[H");
}

static void delay_cycles(volatile uint32_t count)
{
    while (count--)
        ;
}

/* 30 строк, длина каждой строки ровно 60 символов */
static const char * const demo_banner[30] = {
    "+----------------------------------------------------------+", /* 01 */
    "|  __   __ ____  __     __   ____   ___  ____    ____      |", /* 02 */
    "|  \\ \\ / /|  _ \\ \\ \\   / /  |  _ \\ |_ _|/ ___|  / ___|     |", /* 03 */
    "|   \\ V / | |_) | \\ \\ / /   | |_) | | | \\___ \\ | |         |", /* 04 */
    "|    | |  |  _ <   \\ V /    |  _ <  | |  ___) || |___      |", /* 05 */
    "|    |_|  |_| \\_\\   \\_/     |_| \\_\\|___||____/  \\____|     |", /* 06 */
    "+----------------------------------------------------------+", /* 07 */
    "| Architecture : 32-bit RISC-V (RV32IAC + B-extension)     |", /* 08 */
    "| Original Core: Monte Dalrymple (Systemyde / Elektor)     |", /* 09 */
    "| Book         : Inside an Open-Source Processor           |", /* 10 */
    "+----------------------------------------------------------+", /* 11 */
    "| PART OF YRV-PLUS & BASICS-GRAPHICS-MUSIC (BGM) PROJECT   |", /* 12 */
    "| Curated by   : Yuri Panchul                              |", /* 13 */
    "+----------------------------------------------------------+", /* 14 */
    "| About Basics-Graphics-Music (BGM):                       |", /* 15 */
    "|  * Open-source FPGA education & digital design labs      |", /* 16 */
    "|  * Portable across Gowin, Altera, Xilinx & Lattice FPGAs |", /* 17 */
    "|  * Hands-on Verilog RTL: VGA/HDMI graphics, audio & CPUs |", /* 18 */
    "+----------------------------------------------------------+", /* 19 */
    "| Hardware Peripherals in this YRV SoC:                    |", /* 20 */
    "|  * Rabbit-derived Serial Controller (Async & Clocked)    |", /* 21 */
    "|  * Memory-mapped GPIO, Timers & Interrupt Controller     |", /* 22 */
    "|  * Compact 16/32-bit Bus Interface (Zero-wait RAM/ROM)   |", /* 23 */
    "+----------------------------------------------------------+", /* 24 */
    "| Board        : Sipeed Tang Nano 9K (Gowin GW1NR-9 FPGA)  |", /* 25 */
    "| System Clock : 27.000 MHz   |   UART Link: 9600 8N1      |", /* 26 */
    "+----------------------------------------------------------+", /* 27 */
    "| GitHub       : github.com/yuri-panchul/yrv-plus          |", /* 28 */
    "|                https://github.com                        |", /* 29 */
    "+----------------------------------------------------------+"  /* 30 */
};

int main(void)
{
    uart_init();

    while (1) {
        uart_clear_screen();

        for (uint32_t row = 0; row < 30; row++) {
            uart_puts(demo_banner[row]);
            uart_puts("\r\n");
            /* Пауза между строками (~60 мс при 27 МГц) */
            delay_cycles(120000UL);
        }

        /* Пауза перед повторной отрисовкой (~5 секунд) */
        delay_cycles(10000000UL);
    }

    return 0;
}
