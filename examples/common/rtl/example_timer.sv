// Copyright 2025 Apheleia
//
// Description:
// Apheleia Verification Library QEMU interrupt example
//
// A timer. A store to COUNT starts it, and it raises irq when it has counted down.
// irq stays high until the software clears STATUS. The software running on QEMU
// takes irq as an interrupt.
//
//   0x0 COUNT   write: cycles to count, and start. read: cycles left
//   0x4 STATUS  bit 0: timer has expired. write 1 to clear

module example_timer (
    input  logic        clk,
    input  logic        rst_n,

    // Store
    input  logic        wr_valid,
    input  logic [3:0]  wr_addr,
    input  logic [31:0] wr_data,

    // Load: the data is that of rd_addr, in the same cycle
    input  logic [3:0]  rd_addr,
    output logic [31:0] rd_data,

    // Interrupt, level sensitive
    output logic        irq
);

    localparam logic [3:0] COUNT  = 4'h0;
    localparam logic [3:0] STATUS = 4'h4;

    logic [31:0] count;
    logic        running;
    logic        expired;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            count   <= '0;
            running <= 1'b0;
            expired <= 1'b0;
        end else begin
            if (running) begin
                if (count == '0) begin
                    running <= 1'b0;
                    expired <= 1'b1;
                end else begin
                    count <= count - 1'b1;
                end
            end

            if (wr_valid && wr_addr == COUNT) begin
                count   <= wr_data;
                running <= 1'b1;
            end

            if (wr_valid && wr_addr == STATUS && wr_data[0]) begin
                expired <= 1'b0;
            end
        end
    end

    always_comb begin
        case (rd_addr)
            COUNT:   rd_data = count;
            STATUS:  rd_data = {31'b0, expired};
            default: rd_data = '0;
        endcase
    end

    assign irq = expired;

endmodule : example_timer
