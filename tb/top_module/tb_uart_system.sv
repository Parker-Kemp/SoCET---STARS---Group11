// Full system test: everything goes through the UART pins, exactly like the real board.
// For each test: send header + A + B over rx -> FPGA loads, computes, reads back ->
// capture C + clock count on tx -> write CSVs -> python checks C = A @ B.
// Same structure as tb_top_module, but memory is loaded and read ONLY through UART.
module tb_uart_system;

    localparam AS = 8;
    localparam MT = 32; // max tile count
    localparam DATA_W = 8;
    localparam ACC_W = 32;
    localparam NT = 10; // number of tests: 5 edge cases (always minimum of 5) and the rest are random
    localparam CLK_FREQ = 50000000; // 50 MHz like the DE2-115
    localparam BAUD = 5000000; // faster than the real 115200 so the sim doesn't take forever
    localparam CLKS_PER_BIT = CLK_FREQ / BAUD; // 10 clocks per bit

    logic CLK, nRST;
    logic rx, tx, done;

    initial CLK = 0;
    always #10 CLK = ~CLK;

    top_module #(
        .AS      (AS),
        .MT      (MT),
        .CLK_FREQ(CLK_FREQ),
        .BAUD    (BAUD)
     ) DUT (
        .rx         (rx), // PC -> FPGA
        .tx         (tx), // FPGA -> PC
        .CLK        (CLK),
        .nRST       (nRST),
        .start_async(1'b0), // not used, the first header byte starts the job
        .fsm_done   (done)
    );

    string run_dir;
    int return_code;

    task automatic make_run_dir();
        string date;
        int folder_dir, run;

        void'($system("date +%Y-%m-%d > .sim_date.txt"));
        folder_dir = $fopen(".sim_date.txt", "r");
        void'($fscanf(folder_dir, "%s", date));
        $fclose(folder_dir);
        void'($system("rm -f .sim_date.txt"));

        run = 1;
        run_dir = $sformatf("results/csv_records/uart_system/%s_run%0d", date, run);
        while ($system({"test -d ", run_dir}) == 0) begin
            run++;
            run_dir = $sformatf("results/csv_records/uart_system/%s_run%0d", date, run);
        end

        void'($system({"mkdir -p ", run_dir}));
        $display("Saving CSVs to %s", run_dir);
    endtask

    logic signed [DATA_W-1:0] A [NT][AS*MT][AS*MT];
    logic signed [DATA_W-1:0] B [NT][AS*MT][AS*MT];
    logic signed [ACC_W-1:0] C [NT][AS*MT][AS*MT];

    task automatic build_matrices(input int test_num);
        for (int i = 0; i < AS * MT; i++) begin
            for (int j = 0; j < AS * MT; j++) begin
                casez (test_num)
                    0: begin
                        A[test_num][i][j] = DATA_W'(i*AS + j + 1);
                        B[test_num][i][j] = (i == j) ? 1 : 0;
                    end // B = identity, so C must equal A
                    1: begin
                        A[test_num][i][j] = 0;
                        B[test_num][i][j] = 0;
                    end // all zeros
                    2: begin
                        A[test_num][i][j] = 127;
                        B[test_num][i][j] = 127;
                    end // biggest positive
                    3: begin
                        A[test_num][i][j] = -128;
                        B[test_num][i][j] = -128;
                    end // biggest negative
                    4: begin
                        A[test_num][i][j] = (((i+j) % 2) == 1) ? 127 : -128;
                        B[test_num][i][j] = (((i+j) % 2) == 1) ? -128 : 127;
                    end // sign mix
                    default: begin
                        B[test_num][i][j] = $signed(DATA_W'($urandom()));
                        A[test_num][i][j] = $signed(DATA_W'($urandom()));
                    end // randoms
                endcase
            end
        end
    endtask

    int folder_dir_a, folder_dir_b, folder_dir_c;

    // PC SIDE: send one byte on rx (start bit, 8 data bits LSB first, stop bit)
    task automatic send_byte(input logic [7:0] data);
        rx = 0; // start bit
        repeat (CLKS_PER_BIT) @(posedge CLK);
        for (int i = 0; i < 8; i++) begin
            rx = data[i]; // LSB first
            repeat (CLKS_PER_BIT) @(posedge CLK);
        end
        rx = 1; // stop bit
        repeat (CLKS_PER_BIT) @(posedge CLK);
    endtask

    // PC SIDE: receive one byte on tx
    task automatic receive_byte(output logic [7:0] data);
        while (tx == 1) @(posedge CLK); // wait for the start bit (falling edge)
        repeat (CLKS_PER_BIT + CLKS_PER_BIT/2) @(posedge CLK); // skip start bit, land in the middle of bit 0
        for (int i = 0; i < 8; i++) begin
            data[i] = tx; // LSB first
            repeat (CLKS_PER_BIT) @(posedge CLK);
        end
        // now in the middle of the stop bit
        if (tx != 1) $error("stop bit on tx is not 1");
    endtask

    // SEND A: header + every A word, in memory order (same order as uart_driver.py)
    task automatic send_a(input int t, input int tiles_m, input int tiles_n);
        // A(i,k)
        for (int fi = 0; fi < tiles_m; fi++) begin // tile row
            for (int fk = 0; fk < tiles_n; fk++) begin // tile column
                for (int col = 0; col < AS; col++) begin // one word = one column of the tile
                    for (int i = 0; i < AS; i++) begin // slot i = row i of that column
                        send_byte($unsigned(A[t][fi*AS + i][fk*AS + col]));
                    end
                end
            end
        end

        for (int r = 0; r < tiles_m*AS; r++) begin
            $fwrite(folder_dir_a, "%0d", t);
            for (int c = 0; c < tiles_n*AS; c++) begin
                $fwrite(folder_dir_a, ",%0d", A[t][r][c]);
            end
            $fwrite(folder_dir_a, "\n");
        end
    endtask

    // SEND B: every B word, in memory order (tile columns on the outside)
    task automatic send_b(input int t, input int tiles_n, input int tiles_q);
        // B(k,j)
        for (int fj = 0; fj < tiles_q; fj++) begin // tile column
            for (int fk = 0; fk < tiles_n; fk++) begin // tile row
                for (int row = 0; row < AS; row++) begin // one word = one row of the tile
                    for (int i = 0; i < AS; i++) begin // slot i = column i of that row
                        send_byte($unsigned(B[t][fk*AS + row][fj*AS + i]));
                    end
                end
            end
        end

        for (int r = 0; r < tiles_n*AS; r++) begin
            $fwrite(folder_dir_b, "%0d", t);
            for (int c = 0; c < tiles_q*AS; c++) begin
                $fwrite(folder_dir_b, ",%0d", B[t][r][c]);
            end
            $fwrite(folder_dir_b, "\n");
        end
    endtask

    // RECEIVE C: every C word comes back in memory order, each value 4 bytes LSB first,
    // then the 2-byte clock count
    task automatic receive_c(input int t, input int tiles_m, input int tiles_q, output int clks);
        logic [7:0] b0, b1, b2, b3;

        // C(i,j)
        for (int wi = 0; wi < tiles_m; wi++) begin // tile row
            for (int wj = 0; wj < tiles_q; wj++) begin // tile column
                for (int row = 0; row < AS; row++) begin // one word = one row of the tile
                    for (int i = 0; i < AS; i++) begin // slot i = column i of that row
                        receive_byte(b0);
                        receive_byte(b1);
                        receive_byte(b2);
                        receive_byte(b3);
                        C[t][wi*AS + row][wj*AS + i] = $signed({b3, b2, b1, b0});
                    end
                end
            end
        end

        receive_byte(b0); // clock count, 0 byte
        receive_byte(b1); // clock count, 1 byte
        receive_byte(b2); // clock count, 2 byte
        receive_byte(b3); // clock count, 3 byte
        clks = 32'({b3, b2, b1, b0});

        for (int r = 0; r < tiles_m*AS; r++) begin
            $fwrite(folder_dir_c, "%0d", t);
            for (int c = 0; c < tiles_q*AS; c++) begin
                $fwrite(folder_dir_c, ",%0d", C[t][r][c]);
            end
            $fwrite(folder_dir_c, "\n");
        end
    endtask

    task automatic reset();
        nRST = 0;
        rx = 1; // UART line idles high
        repeat (3) @(posedge CLK);
        nRST = 1;
        repeat (3) @(posedge CLK);
    endtask

    initial begin
        int tiles_m;
        int tiles_n;
        int tiles_q;
        int clks;

        // REVIEW: Change these here for different tests with different tile sizes.
        // bigger tiles = longer sim (every byte goes through the UART)
        tiles_m = 32;
        tiles_n = 32;
        tiles_q = 32;
        // tiles_m = $urandom_range(MT, 1);
        // tiles_n = $urandom_range(MT, 1);
        // tiles_q = $urandom_range(MT, 1);

        make_run_dir();

        $display("tiles_m: %0d", tiles_m);
        $display("tiles_n: %0d", tiles_n);
        $display("tiles_q: %0d", tiles_q);

        folder_dir_a = $fopen({run_dir, "/input_a.csv"},  "w");
        folder_dir_b = $fopen({run_dir, "/input_b.csv"},  "w");
        folder_dir_c = $fopen({run_dir, "/output_c.csv"}, "w");

        // HEADER FOR A
        $fwrite(folder_dir_a, "test");
        for (int i = 0; i < tiles_n*AS; i++) begin
            $fwrite(folder_dir_a, ",a%0d", i);
        end
        $fwrite(folder_dir_a, "\n");

        // HEADER FOR B
        $fwrite(folder_dir_b, "test");
        for (int i = 0; i < tiles_q*AS; i++) begin
            $fwrite(folder_dir_b, ",b%0d", i);
        end
        $fwrite(folder_dir_b, "\n");

        // HEADER FOR C
        $fwrite(folder_dir_c, "test");
        for (int i = 0; i < AS*tiles_q; i++) begin
            $fwrite(folder_dir_c, ",c%0d", i);
        end
        $fwrite(folder_dir_c, "\n");

        // reset ONCE: all tests run back to back, like jobs from the PC
        reset();

        for (int t = 0; t < NT; t++) begin
            build_matrices(t); // matrix t

            // header: tiles_m, tiles_n, tiles_q (1 byte each)
            send_byte(8'(tiles_m));
            send_byte(8'(tiles_n));
            send_byte(8'(tiles_q));

            send_a(t, tiles_m, tiles_n);
            send_b(t, tiles_n, tiles_q);

            // FPGA starts computing on its own after the last B word
            receive_c(t, tiles_m, tiles_q, clks);

            $display("Test %0d clks: %0d", t, clks); // CLK CYCLES FOR COMPUTE, sent back over UART
            repeat (20) @(posedge CLK);
        end

        $fclose(folder_dir_a);
        $fclose(folder_dir_b);
        $fclose(folder_dir_c);
        return_code = $system($sformatf("python3 tb/top_module/tb_top_module_verify.py %s", run_dir));
        if (return_code != 0) begin
            $error("Python check failed (rc=%0d)", return_code);
        end
        $finish;
    end
endmodule
