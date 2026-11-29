#ifndef CH552_REGS_H
#define CH552_REGS_H
typedef unsigned char u8;
typedef unsigned int u16;
#define SFR(n, a) __sfr __at(a) n
#define BIT(n, a)                                                                                  \
  __sbit __at(a)                                                                                   \
  n
SFR(P1, 0x90);
SFR(P3, 0xb0);
BIT(LED_N, 0xb0);
SFR(P1_MOD_OC, 0x92);
SFR(P1_DIR_PU, 0x93);
SFR(P3_MOD_OC, 0x96);
SFR(P3_DIR_PU, 0x97);
SFR(SAFE_MOD, 0xa1);
SFR(GLOBAL_CFG, 0xb1);
SFR(CLOCK_CFG, 0xb9);
SFR(PIN_FUNC, 0xc6);
SFR(WAKE_CTRL, 0xa9);
SFR(PCON, 0x87);
SFR(IE, 0xa8);
SFR(IE_EX, 0xe8);
BIT(EA, 0xaf);
SFR(TMOD, 0x89);
SFR(TCON, 0x88);
SFR(TL0, 0x8a);
SFR(TH0, 0x8c);
SFR(TL1, 0x8b);
SFR(TH1, 0x8d);
SFR(T2MOD, 0xc9);
SFR(UDEV_CTRL, 0xd1);
SFR(UEP1_CTRL, 0xd2);
SFR(UEP1_T_LEN, 0xd3);
SFR(UEP2_CTRL, 0xd4);
SFR(USB_INT_FG, 0xd8);
SFR(USB_INT_ST, 0xd9);
SFR(USB_MIS_ST, 0xda);
SFR(USB_RX_LEN, 0xdb);
SFR(UEP0_CTRL, 0xdc);
SFR(UEP0_T_LEN, 0xdd);
SFR(USB_INT_EN, 0xe1);
SFR(USB_CTRL, 0xe2);
SFR(USB_DEV_AD, 0xe3);
SFR(UEP2_DMA_L, 0xe4);
SFR(UEP2_DMA_H, 0xe5);
SFR(UEP4_1_MOD, 0xea);
SFR(UEP2_3_MOD, 0xeb);
SFR(UEP0_DMA_L, 0xec);
SFR(UEP0_DMA_H, 0xed);
SFR(UEP1_DMA_L, 0xee);
SFR(UEP1_DMA_H, 0xef);
#define RX_ACK 0x00
#define RX_NAK 0x08
#define RX_STALL 0x0c
#define TX_ACK 0x00
#define TX_NAK 0x02
#define TX_STALL 0x03
#define AUTO_TOG 0x10
#define R_TOG 0x80
#define T_TOG 0x40
#define TIP 0x08
#define RING 0x10
#define LINES 0x18
#endif
