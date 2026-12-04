`timescale 1ns/1ps

module sync_1_tb;

    logic clk_a = 1'b0;
    logic clk_b = 1'b0;
    logic rst_n = 1'b0;
    logic data_in = 1'b0;
    logic data_out;

    sync_1 dut (.*);

    always #5 clk_a = ~clk_a;
    always #7 clk_b = ~clk_b;

    // waveform dumping for GTKWave
    initial begin
        $dumpfile("sync_1_tb.vcd");
        $dumpvars(0, sync_1_tb);

        // release reset, test data transfer, and then end simulation
        #21 rst_n = 1'b1;
        repeat(2) @(negedge clk_a);
        data_in = 1'b1;
        repeat (3) @(posedge clk_b);
        #50 $finish;
    end

    // at every clk_b posedge, check that data_out matches the value of data_in from 2 clk_a rising edges ago
    property p_check_data_out;
        @(posedge clk_b) disable iff (!rst_n)
        ##2 (data_out == $past(data_in, 2));

    endproperty

    // assert the property
    a_check_data_out : assert property (p_check_data_out) else $error("synchronization failed, data does not match");


endmodule
