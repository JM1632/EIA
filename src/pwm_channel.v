/*
 * Canal PWM — Subgrupo 2 (se instancia tres veces)
 * SPDX-License-Identifier: Apache-2.0
 *
 * - Buffer del duty: copia duty_in solo cuando llega period_end.
 * - Onda: 1 mientras cnt < buffer.
 * - Polaridad: XOR con inv.
 * - Habilitación: con en = 0 la salida vale inv (nivel de reposo).
 * - Salida registrada en un flip-flop (sin glitches).
 */

`default_nettype none

module pwm_channel (
    input  wire       clk,         // Reloj del sistema
    input  wire       rst_n,       // Reset activo en bajo
    input  wire [7:0] cnt,         // Posición dentro del periodo
    input  wire       period_end,  // Momento de cargar el duty nuevo
    input  wire [7:0] duty_in,     // Duty pedido (DUTY0, 1 o 2)
    input  wire       en,          // 1 = canal encendido
    input  wire       inv,         // 1 = polaridad invertida
    output wire       pwm_out      // Onda PWM (pin uo_out[0], [1] o [2])
);

  reg [7:0] duty_buf;   // Pieza 1: buffer del duty (8 flip-flops)
  reg       pwm_q;      // Pieza 5: flip-flop de salida

  wire comp = (cnt < duty_buf);     // Pieza 2: comparador
  wire onda = comp ^ inv;           // Pieza 3: XOR de polaridad
  wire sel  = en ? onda : inv;      // Pieza 4: selector de habilitación

  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      duty_buf <= 8'd0;
      pwm_q    <= 1'b0;
    end else begin
      if (period_end)
        duty_buf <= duty_in;        // Pieza 1: doble buffer
      pwm_q <= sel;                 // Pieza 5: salida registrada
    end
  end

  assign pwm_out = pwm_q;

endmodule
