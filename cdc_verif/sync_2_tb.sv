`timescale 1ns/1ps

module sync_2_tb;

    logic clk = 1'b0;
    logic rst_n = 1'b0;
    logic data_in = 1'b0;
    logic data_out;

    sync_2 #(1) dut (.*);

    always #5 clk = ~clk;

    // waveform dumping for GTKWave
    initial begin
        $dumpfile("sync_2_tb.vcd");
        $dumpvars(0, sync_2_tb);

        #11 rst_n = 1'b1; // release reset between clock edges
        repeat (2) @(negedge clk);
        data_in = 1'b1;
        #50 $finish;
    end

    // at every clk_b posedge, check that data_out matches the value of data_in from 2 clk_a rising edges ago
    property p_check_data_out;
        @(posedge clk) disable iff (!rst_n)
        ##2 (data_out == $past(data_in, 2));

    endproperty

    // assert the property
    a_check_data_out : assert property (p_check_data_out) else $error("synchronization failed, data does not match");
    


endmodule
