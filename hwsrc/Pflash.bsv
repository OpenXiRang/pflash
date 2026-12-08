package Pflash;

import Vector::*;
import RegIf::*;
import PflashRegs::*;

typedef struct {
  Bit#(1) reserved;
} PflashCfg;

interface PflashIfc#(numeric type aw, numeric type dw, numeric type words);
  interface RegIf#(aw, dw) regs;
endinterface

typedef enum { ModeArray, ModeCfi, ModeStatus, ModeProg, ModeEraseSetup } FlashMode deriving (Bits, Eq);

module mkPflash#(PflashCfg cfg)(PflashIfc#(aw, dw, words))
    provisos (Mul#(TDiv#(dw, 8), 8, dw), Add#(_a, 8, aw), Add#(_w0, 32, dw), Add#(_w1, 8, dw));

  PflashRegsIfc#(aw, dw) r <- mkPflashRegs;

  Vector#(words, Reg#(Bit#(32))) mem <- replicateM(mkReg(32'hFFFF_FFFF));
  Reg#(FlashMode) modeR <- mkReg(ModeArray);
  Reg#(Bit#(32))  statR <- mkReg(32'h0000_0080);

  Integer nWords = valueOf(words);
  Bit#(32) idx = r.addr;
  Bit#(32) sec = idx >> 4;
  Bool inBounds = idx < fromInteger(nWords);
  Bool locked = (sec < 32) && (r.lock_mask[sec[4:0]] == 1'b1);

  function Bit#(32) cfiWord(Bit#(32) a);
    case (a)
      0: return 32'h0000_0089;
      1: return 32'h0000_0018;
      16: return 32'h0000_0051;
      17: return 32'h0000_0052;
      18: return 32'h0000_0059;
      default: return 0;
    endcase
  endfunction

  Bit#(32) curRead = case (modeR)
    ModeCfi: cfiWord(idx);
    ModeStatus: statR;
    default: (inBounds ? mem[idx] : 32'hFFFF_FFFF);
  endcase;

  rule drive_id;
    r.arch_id_in(32'h0600_0045);
    r.cap_in(fromInteger(nWords));
    r.version_in(32'h0001_0000);
    r.rdata_in(curRead);
    r.status_in(statR);
  endrule

  interface RegIf regs;
    method ActionValue#(RegRsp#(dw)) access(RegReq#(aw, dw) req);
      Bit#(8) a = truncate(req.addr);
      if (req.write) begin
        Bit#(32) v = truncate(req.wdata);
        if (a == 8'h00) begin
          case (v[7:0])
            8'hFF: modeR <= ModeArray;
            8'h98: modeR <= ModeCfi;
            8'h70: modeR <= ModeStatus;
            8'h50: statR <= 32'h0000_0080;
            8'h40: modeR <= ModeProg;
            8'h20: modeR <= ModeEraseSetup;
            8'hD0: begin
              if (modeR == ModeEraseSetup) begin
                if (!inBounds || locked) begin
                  statR <= 32'h0000_00A2;
                end else begin
                  Bit#(32) base = { idx[31:4], 4'h0 };
                  for (Integer i = 0; i < nWords; i = i + 1) begin
                    if (fromInteger(i) >= base && fromInteger(i) < base + 16)
                      mem[i] <= 32'hFFFF_FFFF;
                  end
                  statR <= 32'h0000_0080;
                end
                modeR <= ModeStatus;
              end
            end
            default: modeR <= ModeArray;
          endcase
        end else if (a == 8'h08 && modeR == ModeProg) begin
          if (!inBounds || locked) begin
            statR <= 32'h0000_0092;
          end else begin
            mem[idx] <= mem[idx] & v;
            statR <= 32'h0000_0080;
          end
          modeR <= ModeStatus;
        end
      end
      let rsp <- r.regs.access(req);
      return rsp;
    endmethod
  endinterface
endmodule

endpackage
