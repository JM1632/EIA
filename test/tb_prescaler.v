/*
 * Testbench sencillo del prescaler (sin cocotb ni make)
 * SPDX-License-Identifier: Apache-2.0
 *
 * Uso, desde la raíz del repositorio:
 *   iverilog -g2012 -o sim_presc.vvp src/prescaler.v test/tb_prescaler.v
 *   vvp sim_presc.vvp
 * Genera prescaler.vcd: ábrelo en Surfer o GTKWave.
 *
 * Fases (se ven en la señal "fase" y en los mensajes de la consola):
 *   1 reset              tick = 0
 *   2 en = 0, presc = 3   tick = 0 aunque pase el tiempo
 *   3 en = 1, presc = 3   un tick cada 4 ciclos
 *   4 presc = 0           tick = 1 en todos los ciclos
 *   5 en = 0 en marcha    tick baja enseguida
 *   6 en = 1, presc = 9   la cuenta arranca de 0: un tick cada 10 ciclos
 *   7 presc = 1000 -> 5   al bajar presc el tick llega enseguida (>=)
 */

`default_nettype none
`timescale 1ns / 1ps

module tb_prescaler;

  reg        clk   = 1'b0;
  reg        rst_n = 1'b0;
  reg        en    = 1'b0;
  reg [15:0] presc = 16'd0;
  wire       tick;

  integer fase    = 0;  // en qué parte de la prueba vamos (para la onda)
  integer errores = 0;

  prescaler dut (
      .clk  (clk),
      .rst_n(rst_n),
      .en   (en),
      .presc(presc),
      .tick (tick)
  );

  // Reloj de 10 MHz: periodo de 100 ns
  always #50 clk = ~clk;

  // Onda para Surfer
  initial begin
    $dumpfile("prescaler.vcd");
    $dumpvars(0, tb_prescaler);
  end

  // ---------------------------------------------------------------
  // Ayudas
  // ---------------------------------------------------------------

  // Espera n flancos de bajada (se lee y se cambia a mitad de ciclo)
  task automatic esperar(input integer n);
    integer i;
    for (i = 0; i < n; i = i + 1) @(negedge clk);
  endtask

  // Cuenta los ticks en n ciclos
  task automatic contar_ticks(input integer n, output integer total);
    integer i;
    begin
      total = 0;
      for (i = 0; i < n; i = i + 1) begin
        @(negedge clk);
        if (tick) total = total + 1;
      end
    end
  endtask

  // Comprueba que en n ciclos haya exactamente 'esperado' ticks
  task automatic comprobar(input integer n, input integer esperado, input [8*48-1:0] que);
    integer total;
    begin
      contar_ticks(n, total);
      if (total == esperado)
        $display("  OK    fase %0d: %0s (%0d ticks en %0d ciclos)", fase, que, total, n);
      else begin
        $display("  ERROR fase %0d: %0s -> se esperaban %0d ticks en %0d ciclos, hubo %0d",
                 fase, que, esperado, n, total);
        errores = errores + 1;
      end
    end
  endtask

  // ---------------------------------------------------------------
  // Prueba
  // ---------------------------------------------------------------

  integer primero;

  initial begin
    $display("Prueba del prescaler");

    // 1: reset con en = 1 y presc = 0 (el caso en que tick podría escaparse)
    fase  = 1;
    en    = 1'b1;
    presc = 16'd0;
    comprobar(5, 0, "durante el reset tick = 0");
    rst_n = 1'b1;

    // 2: deshabilitado
    fase  = 2;
    en    = 1'b0;
    presc = 16'd3;
    comprobar(40, 0, "con en = 0 no hay ticks");

    // 3: habilitado, presc = 3 -> un tick cada 4 ciclos
    fase = 3;
    en   = 1'b1;
    comprobar(40, 10, "presc = 3: un tick cada 4 ciclos");

    // 4: presc = 0 -> tick siempre en 1
    fase  = 4;
    presc = 16'd0;
    esperar(1);
    comprobar(20, 20, "presc = 0: tick siempre en 1");

    // 5: apagar en marcha -> tick baja sin esperar al reloj
    fase = 5;
    en   = 1'b0;
    #1;
    if (tick !== 1'b0) begin
      $display("  ERROR fase 5: tick no bajó en cuanto en = 0");
      errores = errores + 1;
    end
    comprobar(20, 0, "tras en = 0 no hay ticks");

    // 6: volver a habilitar con presc = 9: la cuenta empieza de 0,
    //    así que el primer tick llega 10 ciclos tras habilitar (muestra 9)
    fase  = 6;
    presc = 16'd9;
    en    = 1'b1;
    primero = -1;
    begin : buscar_primero
      integer i;
      for (i = 0; i < 20; i = i + 1) begin
        @(negedge clk);
        if (tick && primero < 0) primero = i;
      end
    end
    if (primero == 9)
      $display("  OK    fase 6: primer tick 10 ciclos tras habilitar (la cuenta arrancó de 0)");
    else begin
      $display("  ERROR fase 6: el primer tick debía llegar en la muestra 9, llegó en la %0d", primero);
      errores = errores + 1;
    end
    comprobar(100, 10, "presc = 9: un tick cada 10 ciclos");

    // 7: con presc grande la cuenta pasa de 5; al bajar presc a 5 el tick
    //    debe llegar enseguida gracias al comparador >=
    fase  = 7;
    presc = 16'd1000;
    esperar(600);
    presc = 16'd5;
    comprobar(2, 1, "al bajar presc el tick llega enseguida (>=)");
    comprobar(60, 10, "presc = 5: un tick cada 6 ciclos");

    // Resultado
    fase = 0;
    esperar(5);
    if (errores == 0) $display("RESULTADO: todo bien");
    else              $display("RESULTADO: %0d errores", errores);
    $finish;
  end

endmodule
