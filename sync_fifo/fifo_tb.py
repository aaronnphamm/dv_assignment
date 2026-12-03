import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge, ReadOnly, Timer

@cocotb.test()
async def test_fifo(dut):
    # must match FIFO_DEPTH in the Verilog code
    depth = 4

    # stores the values that should currently be inside the FIFO
    expected = []

    # resetting the FIFO inputs before starting the clock
    dut.clk.value = 0
    dut.rst_n.value = 0
    dut.in_valid.value = 0
    dut.out_ready.value = 0
    dut.w_data.value = 0

    # generating clock with 10-nanosecond period
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # checks the hardware outputs against the expected FIFO contents
    def check_outputs():
        expected_ready = int(len(expected) < depth)
        expected_valid = int(len(expected) > 0)
        expected_data = expected[0] if expected else 0

        assert int(dut.in_ready.value) == expected_ready, "in_ready is incorrect"
        assert int(dut.out_valid.value) == expected_valid, "out_valid is incorrect"
        assert int(dut.r_data.value) == expected_data, "read data is incorrect or out of order"

    # drives one cycle, updates the expected contents, and checks the result
    async def cycle(in_valid=0, out_ready=0, w_data=0, rst_n=1):
        # inputs testbench values into the DUT, before posedge
        await FallingEdge(dut.clk)
        dut.rst_n.value = rst_n
        dut.in_valid.value = in_valid
        dut.out_ready.value = out_ready
        dut.w_data.value = w_data

        # allowing combinational outputs to settle before posedge
        await Timer(1, unit="ns")
        await ReadOnly()

        # use inputs and expected FIFO values predict if reads/writes should occur
        write_accepted = bool(rst_n and in_valid and len(expected) < depth)
        read_accepted = bool(rst_n and out_ready and len(expected) > 0)

        # checking the old head before its consumed
        # skipping this check during reset because the first reset edge may not have occurred
        if rst_n:
            check_outputs()

        await RisingEdge(dut.clk)
        await ReadOnly()

        # reset discards all stored data and prevents transfers on this edge
        if not rst_n:
            expected.clear()
        else:
            # removing the old head before appending a simultaneous write
            if read_accepted:
                expected.pop(0)
            if write_accepted:
                expected.append(w_data)

        # checking the new outputs after the rising edge
        check_outputs()

    # holds reset low for two rising edges, then releases it
    async def reset_fifo():
        await cycle(rst_n=0)
        await cycle(rst_n=0)
        await cycle(rst_n=1)

    # reads all expected values, checking their order on every cycle
    async def drain_fifo():
        while expected:
            await cycle(out_ready=1)

        # checking that another read cannot produce an extra value
        await cycle(out_ready=1)

    # reset the FIFO at the start of simulation
    await reset_fifo()

    # write one value, then read it
    # out_ready stays low during the write, so this also checks first-word fall-through
    await cycle(in_valid=1, w_data=0x11)
    await cycle(out_ready=1)

    # reading an empty FIFO should not consume anything or change its state
    for _ in range(3):
        await cycle(out_ready=1)

    # simultaneous read and write when empty should only accept the write
    await cycle(in_valid=1, out_ready=1, w_data=0x22)
    await drain_fifo()

    # simultaneous read and write when partially filled should accept both
    await cycle(in_valid=1, w_data=0x31)
    await cycle(in_valid=1, w_data=0x32)
    await cycle(in_valid=1, out_ready=1, w_data=0x33)
    await drain_fifo()

    # filling the FIFO completely
    for i in range(depth):
        await cycle(in_valid=1, w_data=0x40 + i)

    # keeping the same pending word while the full FIFO blocks writes
    pending_data = 0xA5
    for _ in range(3):
        await cycle(in_valid=1, w_data=pending_data)

    # simultaneous read and write when full should only accept the read
    # the producer continues holding the same pending word
    await cycle(in_valid=1, out_ready=1, w_data=pending_data)

    # space is now available, so the pending write should be accepted
    await cycle(in_valid=1, w_data=pending_data)
    await drain_fifo()

    # stalling the reader should keep out_valid high and the head data unchanged
    await cycle(in_valid=1, w_data=0x61)
    await cycle(in_valid=1, w_data=0x62)
    for _ in range(5):
        await cycle(out_ready=0)
    await drain_fifo()

    # resetting while the FIFO contains data should discard the old contents
    await cycle(in_valid=1, w_data=0x71)
    await cycle(in_valid=1, w_data=0x72)
    await reset_fifo()

    # new data should be returned instead of either value stored before reset
    await cycle(in_valid=1, w_data=0x73)
    await drain_fifo()

    # repeatedly filling and draining checks ordering as both pointers wrap
    # using different values each round helps detect stale or duplicated data
    for round_number in range(3):
        for i in range(depth):
            value = 0x80 + round_number * depth + i
            await cycle(in_valid=1, w_data=value)
        await drain_fifo()

    # checking the final empty state during an idle cycle
    await cycle()
