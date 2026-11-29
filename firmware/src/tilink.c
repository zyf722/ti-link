#include "ch552_regs.h"
__xdata __at(0x0000) volatile u8 ep0[64];
__xdata __at(0x0040) volatile u8 ep1[64];
__xdata __at(0x0080) volatile u8 ep2[64];
static const __code u8 dev_desc[] = {18, 1, 0x10, 1, 0, 0, 0, 8, 0x51,
                                     4,  1, 0xe0, 8, 2, 1, 2, 0, 1};
static const __code u8 cfg_desc[] = {9,  2, 32, 0,    1, 1,    0, 0x80, 50, 9,    4,
                                     0,  0, 2,  0xff, 0, 0,    0, 7,    5,  0x81, 2,
                                     32, 0, 0,  7,    5, 0x02, 2, 32,   0,  0};
static const __code u8 lang_desc[] = {4, 3, 9, 4};
static const __code u8 mfg_desc[] = {36,  3, 'T', 0, 'e', 0, 'x', 0, 'a', 0, 's', 0,
                                     ' ', 0, 'I', 0, 'n', 0, 's', 0, 't', 0, 'r', 0,
                                     'u', 0, 'm', 0, 'e', 0, 'n', 0, 't', 0, 's', 0};
static const __code u8 prod_desc[] = {36,  3, 'T', 0, 'I', 0, '-', 0, 'G', 0, 'R', 0,
                                      'A', 0, 'P', 0, 'H', 0, ' ', 0, 'L', 0, 'I', 0,
                                      'N', 0, 'K', 0, ' ', 0, 'U', 0, 'S', 0, 'B', 0};
volatile u8 tick_ms;
volatile u8 configured, suspended, halt_in, halt_out;
volatile u8 out_len, out_pos, in_count, in_busy;
volatile u8 wire_state, purge_pending;
u8 driven, tx_line, rx_line, tx_bit, rx_bit, rx_byte, idle_seen;
u8 wait_ms, receive_ms, last_byte_ms;
u16 last_rx_clock, last_tx_clock;
u8 packet_limit, flush_us, tx_gap_us, cable_status;
u8 ep0_left, ep0_pos, ep0_zlp, ep0_kind, ep0_pending, ep0_arg;
const __code u8* ep0_ptr;
u8 reply[8];

/* LED state is serviced by the foreground only. The successful-byte
 * event is set at complete TI byte boundaries, never by USB polling. */
volatile u8 led_byte_completed;
u8 led_sample_tick, led_activity, led_mode, led_phase, led_recover;
enum { LED_OFF, LED_WAIT, LED_IDLE, LED_BUSY };
#define LED_PERIOD_MS 25u
#define LED_ACTIVITY_TICKS 20u
enum { W_IDLE, W_TX_ACK, W_TX_RELEASE, W_RX_RELEASE, W_RECOVER };
void drive(u8 mask) {
  driven = mask;
  P1 = (P1 & 0x3f) | ((mask & TIP) ? 0x40 : 0) | ((mask & RING) ? 0x80 : 0);
}
u16 short_clock(void) {
  u8 h, l;
  do {
    h = TH1;
    l = TL1;
  } while (h != TH1);
  return ((u16)h << 8) | l;
}
void reset_link(void) {
  drive(0);
  out_len = out_pos = in_count = in_busy = tx_bit = rx_bit = rx_byte = 0;
  wire_state = W_IDLE;
  purge_pending = idle_seen = 0;
  led_byte_completed = 0;
  wait_ms = receive_ms = last_byte_ms = tick_ms;
  last_rx_clock = last_tx_clock = short_clock();
}
void reset_bulk(void) {
  reset_link();
  halt_in = halt_out = 0;
  UEP1_T_LEN = 0;
  if ((P3 & LINES) == LINES)
    wire_state = W_RECOVER;
  UEP1_CTRL = AUTO_TOG | TX_NAK;
  UEP2_CTRL = AUTO_TOG | TX_NAK | ((configured && wire_state != W_RECOVER) ? RX_ACK : RX_NAK);
}
void abort_link(u8 reason) {
  cable_status |= reason;
  drive(0);
  purge_pending = 1;
  idle_seen = 0;
  tx_bit = rx_bit = rx_byte = 0;
  if (!halt_in)
    UEP1_CTRL |= TX_NAK;
  if (!halt_out)
    UEP2_CTRL |= RX_NAK;
  wire_state = W_RECOVER;
}
void arm_in(void) {
  UEP1_T_LEN = in_count;
  in_busy = 1;
  in_count = 0;
  UEP1_CTRL &= 0xfc;
}
void link_task(void) {
  u8 bus = P3 & LINES;
  u8 now = tick_ms;
  if (!configured || suspended || (USB_INT_FG & 3))
    return;
  switch (wire_state) {
  case W_RECOVER:
    if (purge_pending) {
      if (!(USB_MIS_ST & 0x20))
        return;
      out_len = out_pos = in_count = in_busy = 0;
      UEP1_T_LEN = 0;
      purge_pending = 0;
    }
    if (bus)
      idle_seen = 0;
    else if (!idle_seen) {
      idle_seen = 1;
      last_rx_clock = short_clock();
    } else if ((u16)(short_clock() - last_rx_clock) >= 4000u) {
      wire_state = W_IDLE;
      wait_ms = receive_ms = now;
      last_tx_clock = short_clock();
      if (!halt_out)
        UEP2_CTRL &= 0xf3;
    }
    return;
  case W_TX_ACK:
    if (bus & (tx_line ^ LINES)) {
      drive(0);
      wire_state = W_TX_RELEASE;
      wait_ms = now;
    } else if ((u8)(now - wait_ms) >= 200)
      abort_link(2);
    return;
  case W_TX_RELEASE:
    if (!bus) {
      if (++tx_bit == 8) {
        tx_bit = 0;
        out_pos++;
        last_tx_clock = short_clock();
        led_byte_completed = 1;
        if (out_pos == out_len) {
          out_len = out_pos = 0;
          if (!halt_out)
            UEP2_CTRL &= 0xf3;
        }
      }
      wire_state = W_IDLE;
      wait_ms = now;
    } else if ((u8)(now - wait_ms) >= 200)
      abort_link(3);
    return;
  case W_RX_RELEASE:
    if (!(bus & rx_line)) {
      drive(0);
      wire_state = W_IDLE;
      receive_ms = now;
      if (++rx_bit == 8) {
        rx_bit = 0;
        ep1[in_count++] = rx_byte;
        rx_byte = 0;
        last_rx_clock = short_clock();
        last_byte_ms = now;
        led_byte_completed = 1;
        if (in_count >= packet_limit)
          arm_in();
      }
    } else if ((u8)(now - wait_ms) >= 200)
      abort_link(rx_line == TIP ? 0x20 : 0x30);
    return;
  default:
    break;
  }
  if (bus == LINES) {
    abort_link((out_len || in_count || in_busy || rx_bit || tx_bit) ? 0x10 : 0);
    return;
  }
  if (bus) {
    if (halt_in || in_busy)
      return;
    rx_line = bus;
    if (bus == RING)
      rx_byte |= (u8)(1u << rx_bit);
    drive(bus ^ LINES);
    wire_state = W_RX_RELEASE;
    wait_ms = now;
    return;
  }
  if (rx_bit) {
    if ((u8)(now - receive_ms) >= 200)
      abort_link(0x20);
    return;
  }
  if (out_len && !halt_out) {
    if (!tx_bit && tx_gap_us && (u16)(short_clock() - last_tx_clock) < (u16)tx_gap_us * 2u)
      return;
    tx_line = (ep2[out_pos] & (u8)(1u << tx_bit)) ? RING : TIP;
    drive(tx_line);
    wire_state = W_TX_ACK;
    wait_ms = now;
    return;
  }
  if (in_count && !in_busy && !halt_in &&
      ((u16)(short_clock() - last_rx_clock) >= (u16)flush_us * 2u || (u8)(now - last_byte_ms) >= 2))
    arm_in();
}
void ep0_stall(void) {
  ep0_pending = 0;
  UEP0_T_LEN = 0;
  UEP0_CTRL = RX_STALL | TX_STALL;
}
void ep0_stage(void) {
  u8 n = ep0_left > 8 ? 8 : ep0_left, i;
  for (i = 0; i < n; i++)
    ep0[i] = ep0_kind ? reply[ep0_pos++] : ep0_ptr[ep0_pos++];
  ep0_left -= n;
  UEP0_T_LEN = n;
  UEP0_CTRL = (UEP0_CTRL & (R_TOG | T_TOG)) | RX_ACK | TX_ACK;
}
void ep0_send(u8 n, u16 requested) {
  ep0_pos = 0;
  ep0_zlp = (n < requested && !(n & 7));
  ep0_left = requested < n ? (u8)requested : n;
  UEP0_CTRL = R_TOG | T_TOG;
  ep0_stage();
}
void ep0_status(void) {
  UEP0_T_LEN = 0;
  UEP0_CTRL = R_TOG | T_TOG | RX_NAK | TX_ACK;
}
void setup_task(void) {
  u8 rt = ep0[0], req = ep0[1];
  u16 value = (u16)ep0[2] | ((u16)ep0[3] << 8);
  u16 index = (u16)ep0[4] | ((u16)ep0[5] << 8);
  u16 length = (u16)ep0[6] | ((u16)ep0[7] << 8);
  ep0_pending = ep0_left = ep0_zlp = 0;
  if (rt == 0x41 && !index && !length && (req == 0x81 || req == 0x82)) {
    if (req == 0x81) {
      tx_gap_us = (u8)value;
      if (value & 0x8000)
        cable_status &= 0x80;
      if (value & 0x0100)
        cable_status |= 0x80;
    } else {
      if ((value >> 8) > 32) {
        ep0_stall();
        return;
      }
      packet_limit = (value >> 8) ? (u8)(value >> 8) : 32;
      flush_us = (u8)value ? (u8)value : 180;
    }
    ep0_status();
    return;
  }
  if (rt == 0xc1 && req == 0x83 && !value && !index && length == 4) {
    reply[0] = packet_limit;
    reply[1] = flush_us;
    reply[2] = tx_gap_us;
    reply[3] = cable_status;
    ep0_kind = 1;
    ep0_send(4, length);
    return;
  }
  switch (req) {
  case 6:
    if (rt != 0x80)
      break;
    ep0_kind = 0;
    if (value == 0x0100 && !index) {
      ep0_ptr = dev_desc;
      ep0_send(sizeof(dev_desc), length);
      return;
    }
    if (value == 0x0200 && !index) {
      ep0_ptr = cfg_desc;
      ep0_send(sizeof(cfg_desc), length);
      return;
    }
    if ((value >> 8) == 3) {
      if (!(u8)value && !index) {
        ep0_ptr = lang_desc;
        ep0_send(sizeof(lang_desc), length);
        return;
      }
      if (index == 0x0409 || !index) {
        if ((u8)value == 1) {
          ep0_ptr = mfg_desc;
          ep0_send(sizeof(mfg_desc), length);
          return;
        }
        if ((u8)value == 2) {
          ep0_ptr = prod_desc;
          ep0_send(sizeof(prod_desc), length);
          return;
        }
      }
    }
    break;
  case 5:
    if (rt == 0 && !index && !length && value <= 127) {
      ep0_pending = 1;
      ep0_arg = (u8)value;
      ep0_status();
      return;
    }
    break;
  case 9:
    if (rt == 0 && !index && !length && value <= 1) {
      ep0_pending = 2;
      ep0_arg = (u8)value;
      ep0_status();
      return;
    }
    break;
  case 8:
    if (rt == 0x80 && !value && !index && length == 1) {
      reply[0] = configured;
      ep0_kind = 1;
      ep0_send(1, length);
      return;
    }
    break;
  case 0:
    if (value || length != 2)
      break;
    reply[0] = reply[1] = 0;
    if ((rt == 0x80 && !index) || (rt == 0x81 && configured && !index)) {
      ep0_kind = 1;
      ep0_send(2, length);
      return;
    }
    if (rt == 0x82 &&
        (index == 0 || index == 0x80 || (configured && (index == 0x81 || index == 2)))) {
      if (index == 0x81)
        reply[0] = halt_in;
      if (index == 2)
        reply[0] = halt_out;
      ep0_kind = 1;
      ep0_send(2, length);
      return;
    }
    break;
  case 1:
  case 3:
    if (rt == 2 && configured && !value && !length && (index == 0x81 || index == 2)) {
      abort_link(0);
      if (index == 0x81) {
        halt_in = req == 3;
        in_count = in_busy = 0;
        UEP1_T_LEN = 0;
        UEP1_CTRL = AUTO_TOG | (halt_in ? TX_STALL : TX_NAK);
      } else {
        halt_out = req == 3;
        out_len = out_pos = 0;
        UEP2_CTRL = AUTO_TOG | TX_NAK | (halt_out ? RX_STALL : RX_NAK);
      }
      ep0_status();
      return;
    }
    break;
  case 10:
    if (rt == 0x81 && configured && !value && !index && length == 1) {
      reply[0] = 0;
      ep0_kind = 1;
      ep0_send(1, length);
      return;
    }
    break;
  case 11:
    if (rt == 1 && configured && !value && !index && !length) {
      reset_bulk();
      ep0_status();
      return;
    }
    break;
  default:
    break;
  }
  ep0_stall();
}
void usb_isr(void) __interrupt(8) __using(1) {
  u8 token;
  if (USB_INT_FG & 1) {
    USB_DEV_AD = 0;
    configured = suspended = 0;
    P3_DIR_PU |= LINES;
    ep0_pending = ep0_left = ep0_zlp = 0;
    packet_limit = 32;
    flush_us = 180;
    tx_gap_us = cable_status = 0;
    reset_bulk();
    UEP0_T_LEN = 0;
    UEP0_CTRL = TX_NAK;
    USB_INT_FG = 0x1f;
    return;
  }
  if (USB_INT_FG & 2) {
    token = USB_INT_ST & 0x3f;
    switch (token) {
    case 0x30:
      if (USB_RX_LEN == 8)
        setup_task();
      else
        ep0_stall();
      break;
    case 0x20:
      if (ep0_pending) {
        if (ep0_pending == 1)
          USB_DEV_AD = ep0_arg;
        else {
          configured = ep0_arg;
          packet_limit = 32;
          flush_us = 180;
          tx_gap_us = cable_status = 0;
          reset_bulk();
        }
        ep0_pending = 0;
        UEP0_CTRL = TX_NAK;
      } else if (ep0_left) {
        UEP0_CTRL ^= T_TOG;
        ep0_stage();
      } else if (ep0_zlp) {
        ep0_zlp = 0;
        UEP0_CTRL ^= T_TOG;
        ep0_stage();
      } else
        UEP0_CTRL = (UEP0_CTRL & R_TOG) | TX_NAK;
      break;
    case 0x00:
      if ((USB_INT_ST & 0x40) && USB_RX_LEN == 0)
        UEP0_CTRL = TX_NAK;
      else if (USB_INT_ST & 0x40)
        ep0_stall();
      break;
    case 0x21:
      if (!halt_in)
        UEP1_CTRL |= TX_NAK;
      UEP1_T_LEN = 0;
      in_busy = 0;
      break;
    case 0x02:
      if (USB_INT_ST & 0x40) {
        UEP2_CTRL |= RX_NAK;
        if (!configured || USB_RX_LEN > 32) {
          halt_out = 1;
          UEP2_CTRL |= RX_STALL;
        } else if (wire_state != W_RECOVER && !suspended) {
          out_len = USB_RX_LEN;
          out_pos = tx_bit = 0;
          if (!out_len)
            UEP2_CTRL &= 0xf3;
        }
      }
      break;
    default:
      break;
    }
    USB_INT_FG = 2;
  }
  if (USB_INT_FG & 4) {
    suspended = (USB_MIS_ST & 4) ? 1 : 0;
    if (suspended)
      P3_DIR_PU &= ~LINES;
    else
      P3_DIR_PU |= LINES;
    if (suspended) {
      abort_link(
          out_len ? 2 : ((rx_bit || in_count || in_busy || wire_state == W_RX_RELEASE) ? 0x20 : 0));
    }
    USB_INT_FG = 4;
  }
  if (USB_INT_FG & 0x10) {
    abort_link(1);
    USB_INT_FG = 0x10;
  }
}
void timer0_isr(void) __interrupt(1) __using(2) {
  TH0 = 0xf8;
  TL0 = 0x30;
  tick_ms++;
}
unsigned char _sdcc_external_startup(void) {
  P1 &= 0x3f;
  P1_MOD_OC &= 0x3f;
  P1_DIR_PU |= 0xc0;
  P3 |= 0x19;
  P3_MOD_OC |= 0x19;
  P3_DIR_PU |= 0x18;
  P3_DIR_PU &= 0xfe;
  return 0;
}
/* Called with interrupts enabled, at a whole-byte boundary or recovery.
 * No USB/TI register accesses other than atomic P3.0 latch masks. */
void led_task(void) {
  u8 mode;
  led_sample_tick = tick_ms;
  if (!configured || suspended) {
    P3 |= 1;
    led_mode = LED_OFF;
    led_phase = led_activity = led_recover = 0;
    led_byte_completed = 0;
    return;
  }
  if (wire_state == W_RECOVER) {
    led_byte_completed = 0;
    if (led_mode == LED_OFF)
      led_recover = 4;
    else if (led_recover < 4)
      ++led_recover;
  } else {
    led_recover = 0;
    if (led_byte_completed) {
      led_byte_completed = 0;
      led_activity = LED_ACTIVITY_TICKS;
    }
  }
  if (led_recover >= 4) {
    led_activity = 0;
    mode = LED_WAIT;
  } else {
    mode = led_activity ? LED_BUSY : LED_IDLE;
    if (led_activity)
      --led_activity;
  }
  if (mode != led_mode) {
    led_mode = mode;
    led_phase = 0;
  }
  if (mode == LED_WAIT) {
    if (led_phase < 8)
      P3 &= 0xfe;
    else
      P3 |= 1;
    if (++led_phase >= 80)
      led_phase = 0;
  } else if (mode == LED_BUSY) {
    if (led_phase < 5)
      P3 |= 1;
    else
      P3 &= 0xfe;
    if (++led_phase >= 10)
      led_phase = 0;
  } else
    P3 &= 0xfe;
}

void main(void) {
  EA = 0;
  SAFE_MOD = 0x55;
  SAFE_MOD = 0xaa;
  CLOCK_CFG = 0x86;
  SAFE_MOD = 0;
  tick_ms = configured = suspended = 0;
  packet_limit = 32;
  flush_us = 180;
  tx_gap_us = cable_status = 0;
  TMOD = 0x11;
  T2MOD = 0;
  TH0 = 0xf8;
  TL0 = 0x30;
  TH1 = TL1 = 0;
  TCON = 0x50;
  reset_bulk();
  USB_CTRL = 0x06;
  USB_CTRL = 0;
  UEP0_DMA_L = UEP0_DMA_H = UEP1_DMA_H = UEP2_DMA_H = 0;
  UEP1_DMA_L = 0x40;
  UEP2_DMA_L = 0x80;
  UEP4_1_MOD = 0x40;
  UEP2_3_MOD = 0x08;
  UEP0_T_LEN = 0;
  UEP0_CTRL = TX_NAK;
  USB_DEV_AD = 0;
  PIN_FUNC |= 0x80;
  UDEV_CTRL = 0x81;
  USB_INT_FG = 0x1f;
  USB_INT_EN = 0x17;
  IE_EX = 4;
  IE = 0x82;
  USB_CTRL = 0x29;
  for (;;) {
    EA = 0;
    link_task();
    EA = 1;
    if (suspended) {
      EA = 0;
      /* Turn the LED off before entering power-down; never wait for a tick. */
      P3 |= 1;
      led_mode = LED_OFF;
      led_phase = led_activity = led_recover = 0;
      led_byte_completed = 0;
      led_sample_tick = tick_ms;
      SAFE_MOD = 0x55;
      SAFE_MOD = 0xaa;
      WAKE_CTRL = 0x80;
      SAFE_MOD = 0;
      if ((USB_MIS_ST & 4) && !(USB_INT_FG & 7))
        PCON |= 2;
      __asm nop __endasm;
      SAFE_MOD = 0x55;
      SAFE_MOD = 0xaa;
      WAKE_CTRL = 0;
      SAFE_MOD = 0;
      EA = 1;
    } else if ((u8)(tick_ms - led_sample_tick) >= LED_PERIOD_MS &&
               (!configured || wire_state == W_RECOVER ||
                (wire_state == W_IDLE && !tx_bit && !rx_bit))) {
      led_task();
    }
  }
}
