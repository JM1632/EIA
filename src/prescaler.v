/*
 * Prescaler — Subgrupo 1
 * SPDX-License-Identifier: Apache-2.0
 *
 * Genera un pulso tick de un ciclo cada presc + 1 ciclos de clk.
 * Usa comparación >= (no ==) para tolerar que presc baje en marcha.
 * Con presc = 0 y en = 1, tick vale 1 siempre.
 *
 * Habilitación (en = CTRL[7]):
 *   - en = 0: la cuenta se queda en 0 y tick vale 0. El PWM se congela.
 *   - en = 1: la cuenta arranca desde 0, así el primer tick siempre llega
 *     presc + 1 ciclos después de habilitar (nunca a mitad de una cuenta vieja).
 */

`default_nettype none

module prescaler (
    input  wire        clk,    // Reloj del sistema
    input  wire        rst_n,  // Reset activo en bajo
    input  wire        en,     // 1 = el prescaler cuenta
    input  wire [15:0] presc,  // Un tick cada presc + 1 ciclos
    output wire        tick    // Pulso de un ciclo: avanza un paso ahora
);

  reg [15:0] count;
  reg        tick_q;

  always @(posedge clk) begin
    if (!rst_n || !en) begin
      count  <= 16'd0;         // en reset o deshabilitado: cuenta parada en 0
      tick_q <= 1'b0;
    end else if (count >= presc) begin
      // >= para que, si presc baja por debajo de count, el tick llegue
      // enseguida y no 65 536 ciclos después
      count  <= 16'd0;
      tick_q <= 1'b1;
    end else begin
      count  <= count + 16'd1;
      tick_q <= 1'b0;
    end
  end

  // & en: al deshabilitar, tick baja en el acto, sin esperar al reloj
  assign tick = tick_q & en;

endmodule
