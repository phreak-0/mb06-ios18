#include <stdint.h>
#include <stddef.h>
#define MEM4(addr) *(volatile uint32_t*)(addr)
#define DELAY(n) { unsigned _count = n; do __asm__ __volatile__(""); while (--_count); }
#define NAND_BASE 0xc0150000
#define NAND_REG(x) MEM4(NAND_BASE + x)
#define RTC_BASE 0xc0030000
#define DMA_BASE 0xc0070000
#define REG_SAVE_AREA 0x100000

static void wd_clear(void) { MEM4(RTC_BASE + 0x1c) |= 1; }
static int wait_bits(uint32_t addr, uint32_t mask, uint32_t val, unsigned n) {
	n *= 2180; do if ((MEM4(addr) & mask) == val) return 0; while (--n); return 1;
}
static void device_disable(uint32_t msk, uint32_t idx) { MEM4(0xc0000000 + idx*4) &= ~msk; DELAY(0x10*8) }
static void device_reset(uint32_t msk, uint32_t idx) { device_disable(msk, idx); MEM4(0xc0000000 + idx*4) |= msk; DELAY(0x10*8) }
static void nand_clean(void) { NAND_REG(0) &= ~1; NAND_REG(0) |= 1; wait_bits(NAND_BASE+4,1u<<31,0,10); }

static void nand_power(int a0, int a1, int a2) {
	uint32_t buf = REG_SAVE_AREA; int i;
	for (i = 0; i < 0x48; i += 4) { if (i == 0x34) i += 0xc; MEM4(buf+0x50+i) = MEM4(0xc01c0004+i); }
	a0 = a0<<12|1; a1 = a1<<12|1; a2 = a2<<12|1;
	MEM4(0xc01c0004)=a1; MEM4(0xc01c0008)=a1; MEM4(0xc01c000c)=a1; MEM4(0xc01c0010)=a1;
	MEM4(0xc01c0014)=a1; MEM4(0xc01c0018)=a1; MEM4(0xc01c001c)=a1; MEM4(0xc01c0020)=a1;
	MEM4(0xc01c0024)=a2; MEM4(0xc01c0028)=a2; MEM4(0xc01c002c)=a0; MEM4(0xc01c0030)=a0;
	MEM4(0xc01c0034)=a2; MEM4(0xc01c0044)=a2|0x100; MEM4(0xc01c0048)=a0;
}
static void nand_select(uint32_t cs) {
	if (cs < 4) { uint32_t v = NAND_REG(0) & ~0x78; NAND_REG(0) = v|(8u<<cs)|1; }
	else NAND_REG(0) &= ~0x78;
}
static void nand_reset(void) {
	NAND_REG(0x20)=0xff; NAND_REG(0x24)=0x62; NAND_REG(0x38)|=1;
	wait_bits(NAND_BASE+4,1u<<31,0,100); wait_bits(NAND_BASE+4,2,2,10);
}
static int nand_read_status(void) {
	uint32_t old38=NAND_REG(0x38), old0c=NAND_REG(0xc), st; unsigned tries=0x10000;
	NAND_REG(0x38) = old38 & ~0x1f; NAND_REG(0) &= ~0x100; NAND_REG(0xc) = 2;
	do { wd_clear(); NAND_REG(0x20)=0x70; NAND_REG(0x24)=0x61;
		NAND_REG(0x38)=(NAND_REG(0x38)&~3u)|1;
		wait_bits(NAND_BASE+4,1u<<31,0,10); wait_bits(NAND_BASE+4,0x10,0x10,10);
		st = NAND_REG(0x10);
	} while (!(st & 0x40) && --tries);
	NAND_REG(0xc)=old0c; NAND_REG(0x38)=old38; NAND_REG(0)|=0x100; return st&0xff;
}
static void nand_init(void) {
	uint32_t buf = REG_SAVE_AREA;
	MEM4(buf+0x34)=MEM4(0xc0001008); MEM4(0xc0001008)|=3;
	MEM4(buf+0x44)=MEM4(0xc0001010); MEM4(0xc0001010)=0x10;
	device_reset(2,0); device_reset(1,0); nand_power(3,2,1);
	NAND_REG(8) &= ~0xf0; NAND_REG(0x38)=(NAND_REG(0x38)&~0x1c)|0x9c; NAND_REG(0)|=0x100;
	nand_clean(); nand_select(0); nand_reset(); DELAY(0x500*2) nand_select(0xff);
}
static void nand_deinit(void) {
	uint32_t buf = REG_SAVE_AREA; int i;
	nand_select(0xff); device_disable(2,0); device_disable(1,0);
	for (i=0;i<0x48;i+=4) { if (i==0x34) i+=0xc; MEM4(0xc01c0004+i)=MEM4(buf+0x50+i); }
	MEM4(0xc0001010)=MEM4(buf+0x44); MEM4(0xc0001008)=MEM4(buf+0x34);
}
static void nand_read_id(uint32_t *buf) {
	uint32_t old0=NAND_REG(0),old8=NAND_REG(8),oldc=NAND_REG(0xc),old38=NAND_REG(0x38);
	nand_select(0); NAND_REG(0xc)=8; NAND_REG(0x18)=0; NAND_REG(0)&=~0x100; NAND_REG(8)&=~0x70;
	NAND_REG(0x20)=0x90; NAND_REG(0x24)=0x69; NAND_REG(0x38)=(NAND_REG(0x38)&~0xffu)|1;
	wait_bits(NAND_BASE+4,1u<<31,0,10); wait_bits(NAND_BASE+4,0x10,0x10,10);
	buf[0]=NAND_REG(0x10); buf[1]=NAND_REG(0x10);
	NAND_REG(0)=old0; NAND_REG(8)=old8; NAND_REG(0xc)=oldc; NAND_REG(0x38)=old38;
}
static uint32_t nand_erase_block(uint32_t rowaddr) {
	uint32_t st; wd_clear(); nand_select(0);
	NAND_REG(8)=(NAND_REG(8)&~0x70)|0x20; NAND_REG(0x18)=rowaddr;
	NAND_REG(0x20)=0xd060; NAND_REG(0x24)=0x6068; NAND_REG(0x38)|=1;
	wait_bits(NAND_BASE+4,1u<<31,0,200); st=nand_read_status(); nand_select(0xff); return st;
}
static uint32_t nand_write_page(uint32_t rowaddr, uint32_t src, uint32_t ud0, uint32_t ud1) {
	uint32_t st; int err=0; wd_clear(); nand_select(0);
	NAND_REG(0)=(NAND_REG(0)&~0x3000)|0x100; NAND_REG(0x5c)=0;
	NAND_REG(8)=(NAND_REG(8)&~0x373)|0x122; NAND_REG(0xc)=4<<8;
	NAND_REG(0x4c)=ud0; NAND_REG(0x50)=ud1;
	NAND_REG(0x38)=(NAND_REG(0x38)&~0xf1f)|(7u<<8)|0x9c;
	NAND_REG(0x18)=rowaddr; NAND_REG(0x14)=0x2000u<<16;
	NAND_REG(0x20)=0x80; NAND_REG(0x24)=0x6c; NAND_REG(0x28)=0x8585;
	NAND_REG(0x2c)=0x7565; NAND_REG(0x30)=0x10; NAND_REG(0x34)=0x60; NAND_REG(0x38)|=3;
	MEM4(DMA_BASE+0x400)=0x9800; MEM4(DMA_BASE+0x408)=src;
	MEM4(DMA_BASE+0x410)=NAND_BASE+0x10; MEM4(DMA_BASE+0x418)=0x2000; MEM4(DMA_BASE+0x404)=1;
	err|=wait_bits(DMA_BASE+0x404,1,0,200); err|=wait_bits(NAND_BASE+4,1u<<31,0,200);
	st=nand_read_status(); nand_clean(); nand_select(0xff); return st|((uint32_t)err<<8);
}
void* entry_main(void) {
	volatile uint32_t *p = (void*)0x11ffd0; uint32_t op = p[2];
	p[0] = (uint32_t)(p+6); p[1] = 16;
	if (op == 1) { uint32_t id[2]={0,0}; nand_init(); nand_read_id(id);
		p[6]=0x4f4b4944; p[7]=id[0]; p[8]=id[1]; p[9]=NAND_REG(8);
	} else if (op == 2) { p[6]=nand_erase_block(p[3]); p[7]=0;
	} else if (op == 3) { p[6]=nand_write_page(p[3],0x11a000,p[4],p[5]); p[7]=0;
	} else if (op == 0x80) { nand_deinit(); p[6]=0; }
	return (void*)p;
}
