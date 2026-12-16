// Copyright 2025 Apheleia
//
// Description:
// Apheleia Verification Library QEMU AMBA example
//
// An AXI and an APB bus, each driven by a UVC. The loads and stores of the CPU are the traffic.

module example_hdl();

    logic clk, rst_n;

    // Memory: 64-bit data, with IDs so that accesses can be outstanding together
    axi_if#(.ADDR_WIDTH(32),
            .DATA_WIDTH(64),
            .ID_W_WIDTH(3),
            .ID_R_WIDTH(3),
            .WSTRB_Present(1),
            .SIZE_Present(1)) axi_if();

    assign axi_if.aclk    = clk;
    assign axi_if.aresetn = rst_n;

    // Peripheral registers: 32-bit data, one access at a time
    apb_if#(.VERSION(4),
            .ADDR_WIDTH(16),
            .DATA_WIDTH(32),
            .Pstrb_Support(1)) apb_if();

    assign apb_if.pclk    = clk;
    assign apb_if.presetn = rst_n;

endmodule : example_hdl
