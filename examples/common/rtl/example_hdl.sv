// Copyright 2025 Apheleia
//
// Description:
// Apheleia Verification Library QEMU example
//
// A memory with separate store and load channels. Every request carries an ID
// and is answered LATENCY cycles later, so several requests can be outstanding.
// The loads and stores of the software running on QEMU appear on these signals.

module example_hdl #(
    parameter int LATENCY = 4,   // Cycles from request to response (>= 2)
    parameter int ID_W    = 5,   // Width of the request ID
    parameter int ADDR_W  = 14   // Address bits decoded by the memory (16KB: a 4KB section for each of four CPUs)
) (
    input  logic            clk,
    input  logic            rst_n,

    // Store request
    input  logic            wr_req_valid,
    input  logic [ID_W-1:0] wr_req_id,
    input  logic [31:0]     wr_req_addr,
    input  logic [31:0]     wr_req_data,
    input  logic [3:0]      wr_req_strb,

    // Store response
    output logic            wr_rsp_valid,
    output logic [ID_W-1:0] wr_rsp_id,

    // Load request
    input  logic            rd_req_valid,
    input  logic [ID_W-1:0] rd_req_id,
    input  logic [31:0]     rd_req_addr,

    // Load response
    output logic            rd_rsp_valid,
    output logic [ID_W-1:0] rd_rsp_id,
    output logic [31:0]     rd_rsp_data,

    // Number of requests which have not completed their response
    output logic [ID_W:0]   wr_outstanding,
    output logic [ID_W:0]   rd_outstanding
);

    localparam int WORDS = 1 << (ADDR_W - 2);

    logic [31:0]       mem [WORDS];

    // Request pipelines - the last stage is the response
    logic              wr_valid_q [LATENCY];
    logic [ID_W-1:0]   wr_id_q    [LATENCY];
    logic              rd_valid_q [LATENCY];
    logic [ID_W-1:0]   rd_id_q    [LATENCY];
    logic [ADDR_W-3:0] rd_word_q  [LATENCY];

    initial begin
        for (int i = 0; i < WORDS; i++) begin
            mem[i] = '0;
        end
    end

    // A store updates the memory when it is requested
    always_ff @(posedge clk) begin
        if (wr_req_valid) begin
            for (int b = 0; b < 4; b++) begin
                if (wr_req_strb[b]) begin
                    mem[wr_req_addr[ADDR_W-1:2]][8*b +: 8] <= wr_req_data[8*b +: 8];
                end
            end
        end
    end

    // A load reads the memory as its response is produced
    always_ff @(posedge clk) begin
        rd_rsp_data <= mem[rd_word_q[LATENCY-2]];
    end

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            for (int i = 0; i < LATENCY; i++) begin
                wr_valid_q[i] <= 1'b0;
                wr_id_q[i]    <= '0;
                rd_valid_q[i] <= 1'b0;
                rd_id_q[i]    <= '0;
                rd_word_q[i]  <= '0;
            end
            wr_outstanding <= '0;
            rd_outstanding <= '0;
        end else begin
            wr_valid_q[0] <= wr_req_valid;
            wr_id_q[0]    <= wr_req_id;
            rd_valid_q[0] <= rd_req_valid;
            rd_id_q[0]    <= rd_req_id;
            rd_word_q[0]  <= rd_req_addr[ADDR_W-1:2];

            for (int i = 1; i < LATENCY; i++) begin
                wr_valid_q[i] <= wr_valid_q[i-1];
                wr_id_q[i]    <= wr_id_q[i-1];
                rd_valid_q[i] <= rd_valid_q[i-1];
                rd_id_q[i]    <= rd_id_q[i-1];
                rd_word_q[i]  <= rd_word_q[i-1];
            end

            wr_outstanding <= wr_outstanding + (ID_W+1)'(wr_req_valid) - (ID_W+1)'(wr_rsp_valid);
            rd_outstanding <= rd_outstanding + (ID_W+1)'(rd_req_valid) - (ID_W+1)'(rd_rsp_valid);
        end
    end

    assign wr_rsp_valid = wr_valid_q[LATENCY-1];
    assign wr_rsp_id    = wr_id_q[LATENCY-1];
    assign rd_rsp_valid = rd_valid_q[LATENCY-1];
    assign rd_rsp_id    = rd_id_q[LATENCY-1];

endmodule : example_hdl
