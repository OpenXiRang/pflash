"""Pflash behavioral testbench: CFI query, word program, sector erase, and lock protection."""
import pathlib
import sys

out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
out.mkdir(parents=True, exist_ok=True)

(out / "PflashTb.bsv").write_text('''package PflashTb;

import RegIf::*;
import Pflash::*;

(* synthesize *)
module mkPflashTb(Empty);
  PflashIfc#(8, 32, 64) dut <- mkPflash(PflashCfg { reserved: 0 });
  Reg#(Bit#(8)) cyc <- mkReg(0);
  Reg#(Bool) bad <- mkReg(False);

  rule tick;
    cyc <= cyc + 1;
  endrule

  rule run (cyc >= 2 && cyc[0] == 0);
    case (cyc >> 1)
      1: begin
        let rsp <- dut.regs.access(RegReq { addr: 8'hF4, write: False, wdata: 0, wstrb: 4'hF });
        if (rsp.rdata != 32'h0600_0045) begin $display("FAIL arch_id=%08h", rsp.rdata); bad <= True; end
        let _ <- dut.regs.access(RegReq { addr: 8'h00, write: True, wdata: 32'h98, wstrb: 4'hF });
      end
      2: begin
        let _ <- dut.regs.access(RegReq { addr: 8'h04, write: True, wdata: 16, wstrb: 4'hF });
      end
      4: begin
        let rsp <- dut.regs.access(RegReq { addr: 8'h0C, write: False, wdata: 0, wstrb: 4'hF });
        if (rsp.rdata != 32'h51) begin $display("FAIL cfi Q=%08h", rsp.rdata); bad <= True; end
        let _ <- dut.regs.access(RegReq { addr: 8'h04, write: True, wdata: 3, wstrb: 4'hF });
      end
      5: begin
        let _ <- dut.regs.access(RegReq { addr: 8'h00, write: True, wdata: 32'h40, wstrb: 4'hF });
      end
      6: begin
        let _ <- dut.regs.access(RegReq { addr: 8'h08, write: True, wdata: 32'h1234_5678, wstrb: 4'hF });
      end
      7: begin
        let _ <- dut.regs.access(RegReq { addr: 8'h00, write: True, wdata: 32'hFF, wstrb: 4'hF });
      end
      9: begin
        let rsp <- dut.regs.access(RegReq { addr: 8'h0C, write: False, wdata: 0, wstrb: 4'hF });
        if (rsp.rdata != 32'h1234_5678) begin $display("FAIL prog=%08h", rsp.rdata); bad <= True; end
        let _ <- dut.regs.access(RegReq { addr: 8'h14, write: True, wdata: 32'h0000_0001, wstrb: 4'hF });
      end
      10: begin
        let _ <- dut.regs.access(RegReq { addr: 8'h00, write: True, wdata: 32'h20, wstrb: 4'hF });
      end
      11: begin
        let _ <- dut.regs.access(RegReq { addr: 8'h00, write: True, wdata: 32'hD0, wstrb: 4'hF });
      end
      13: begin
        let rsp <- dut.regs.access(RegReq { addr: 8'h10, write: False, wdata: 0, wstrb: 4'hF });
        if (rsp.rdata[1] != 1'b1) begin $display("FAIL lock err=%08h", rsp.rdata); bad <= True; end
        let _ <- dut.regs.access(RegReq { addr: 8'h14, write: True, wdata: 0, wstrb: 4'hF });
      end
      14: begin
        let _ <- dut.regs.access(RegReq { addr: 8'h00, write: True, wdata: 32'h20, wstrb: 4'hF });
      end
      15: begin
        let _ <- dut.regs.access(RegReq { addr: 8'h00, write: True, wdata: 32'hD0, wstrb: 4'hF });
      end
      16: begin
        let _ <- dut.regs.access(RegReq { addr: 8'h00, write: True, wdata: 32'hFF, wstrb: 4'hF });
      end
      18: begin
        let rsp <- dut.regs.access(RegReq { addr: 8'h0C, write: False, wdata: 0, wstrb: 4'hF });
        if (rsp.rdata != 32'hFFFF_FFFF) begin $display("FAIL erase=%08h", rsp.rdata); bad <= True; end
      end
      default: if ((cyc >> 1) >= 19) begin
        if (bad) $finish(1);
        else begin $display("PASS PflashTb"); $finish(0); end
      end
    endcase
  endrule
endmodule

endpackage
''', encoding="utf-8")
