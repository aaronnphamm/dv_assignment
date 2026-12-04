
module arbiter_formal (
    input wire clk
);

    //anyseq is special to Yosys, just lets Yosys know that req can be anything
    (* anyseq *) reg [3:0] req;

    reg rst_n = 1'b0;

    always_ff @(posedge clk) begin
        rst_n <= 1'b1;
    end

    wire [3:0] grant;

    rr_arbiter dut (
        .clk(clk),
        .rst_n(rst_n),
        .req(req),
        .grant(grant)
    );

    
    //Property A: Mutual exclusion
    always @(posedge clk) begin
        if (rst_n) begin
            //TODO: write an assert to detect mutual exclusion
            assert ($onehot0(grant)); // at most one grant
        end
    end

    
    //Property B: Grant validity
    always @(posedge clk) begin
        if (rst_n) begin
            //TODO: write an assert to detect grant validity
            assert ((grant & ~req) == 4'b0000);
        end
    end

    
// Property C: Bounded Fairness
for (genvar i = 0; i < 4; i++) begin : grant_fairness // generate property for each request
    logic [1:0] cycles_missed;

    always @(posedge clk) begin
        if (!rst_n || !req[i] || grant[i]) begin // reset counter if any occurs
            cycles_missed <= 2'd0;
        end else begin
            assert (cycles_missed < 2'd3); // ensure 4+ missed cycles do not occur
            cycles_missed <= cycles_missed + 2'd1;
        end
    end
end
endmodule
