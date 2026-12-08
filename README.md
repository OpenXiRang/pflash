# pflash

QEMU `cfi-flash` (`cfi.pflash01`) parallel NOR flash controller with CFI query, word program, sector erase, and block lock.

## Registers

| Offset | Name | Description |
| :---: | :---: | :---: |
| 0x00 | `cmd` | CFI command (`0xFF` Read Array, `0x98` CFI Query, `0x70` Status, `0x50` Clear, `0x40` Program, `0x20`/`0xD0` Erase) |
| 0x04 | `addr` | Word address inside NOR array |
| 0x08 | `wdata` | Program data word |
| 0x0C | `rdata` | Read word / CFI query word / Status register |
| 0x10 | `status` | CFI status (`bit 7` ready, `bit 4` program err, `bit 5` erase err, `bit 1` lock err) |
| 0x14 | `lock` | Sector lock bitmask (`1` = write/erase protected) |

