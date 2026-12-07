// c_sender.sv
//
// Reads the results out of RAM C and hands them to word_to_byte, then sends
// the 4-byte clock-cycle count. Mirror image of uart_loader:
//   uart_loader: counter picks WHERE each incoming word is WRITTEN
//   c_sender:    counter picks WHERE each outgoing word is READ from
//
// Bytes sent back to the PC for one job:
//   C words: tiles_m * tiles_q * AS   (AS*4 bytes each, value 0 first, LSB first)
//   cycle count: 4 bytes, LSB first
//
// RAM C has a 1-cycle read delay: put an address out, the word comes back
// after the next clock edge. That is why there is a READ state before SEND.
//
// Handshake with the top FSM:
//   start is held high by the FSM during READBACK. c_sender runs once,
//   pulses done for 1 cycle, then waits for start to go low again.

module c_sender #(
  parameter int AS     = 8,                    // values per C word
  parameter int MT     = 32,                   // max tiles per matrix side
  parameter int ADDR_W = $clog2(MT * MT * AS), // RAM address width (13)
  parameter int TILE_W = $clog2(MT + 1)        // holds 1..MT (6 bits)
) (
  input  logic clk,
  input  logic rst_n,                          // active-low reset

  // from the top module
  input  logic              start,             // high during READBACK
  input  logic [TILE_W-1:0] tiles_m, tiles_q,  // from the tile registers
  input  logic [31:0]       cycle_count,       // compute clock cycles (counter in top_module)
  output logic              done,              // 1-cycle pulse when everything is handed off

  // RAM C read port
  output logic [ADDR_W-1:0]  rd_addr,
  input  logic [AS*32-1:0]   rd_data,          // valid 1 cycle after rd_addr

  // to word_to_byte
  output logic [AS*32-1:0]       cword,
  output logic                   cword_valid,
  output logic [$clog2(AS*4):0]  cword_nbytes,
  input  logic                   cword_ready
);

  typedef enum logic [2:0] {
    IDLE,    // waiting for start
    READ,    // address is out; RAM C returns the word after this clock edge
    SEND,    // word is ready; wait until word_to_byte takes it
    COUNT,   // all C words taken; hand over the cycle count (4 bytes)
    FLUSH,   // wait until word_to_byte has passed every byte to uart_tx
    FINISH   // pulse done, then wait for start to drop
  } state_t;

  state_t state;

  logic [ADDR_W-1:0] addr;                     // which C word we're on
  logic [ADDR_W-1:0] last_addr;                // tiles_m * tiles_q * AS - 1

  assign rd_addr = addr;

  // What goes to word_to_byte depends only on the state (combinational).
  always_comb begin
    cword        = rd_data;                    // default: the word from RAM C
    cword_valid  = 1'b0;
    cword_nbytes = ($clog2(AS*4)+1)'(AS * 4);  // a full C word = 32 bytes
    casez (state)
      SEND: begin
        cword_valid = 1'b1;
      end
      COUNT: begin
        cword        = {{(AS*32-32){1'b0}}, cycle_count}; // count in the lowest 4 bytes
        cword_valid  = 1'b1;
        cword_nbytes = ($clog2(AS*4)+1)'(4);
      end
      default: begin end
    endcase
  end

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      state     <= IDLE;
      addr      <= '0;
      last_addr <= '0;
      done      <= 1'b0;
    end else begin
      done <= 1'b0;                            // pulse default

      casez (state)
        IDLE: if (start) begin
          addr      <= '0;
          last_addr <= ADDR_W'(tiles_m * tiles_q * AS - 1);
          state     <= READ;
        end

        READ: begin
          state <= SEND;                       // RAM C output is valid next cycle
        end

        SEND: if (cword_ready) begin           // word_to_byte takes the word at this edge
          if (addr == last_addr) begin
            state <= COUNT;                    // that was the last C word
          end else begin
            addr  <= addr + 1'b1;
            state <= READ;                     // fetch the next word
          end
        end

        COUNT: if (cword_ready) begin          // word_to_byte takes the count
          state <= FLUSH;
        end

        FLUSH: if (cword_ready) begin          // word_to_byte is idle again: all bytes passed on
          done  <= 1'b1;
          state <= FINISH;
        end

        FINISH: if (!start) begin              // FSM has left READBACK
          state <= IDLE;
        end

        default: state <= IDLE;
      endcase
    end
  end

endmodule
