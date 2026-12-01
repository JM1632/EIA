/*
 * Sincronizador — Subgrupo 4
 * SPDX-License-Identifier: Apache-2.0
 *
 * Alinea SCK, MOSI y CS_n al reloj del chip (2 flip-flops por señal)
 * y genera un pulso de un ciclo cuando SCK sube (sck_rise) o baja (sck_fall).
 * Tras el reset, los flip-flops de CS_n valen 1 y los demás 0.
 *
 * ESQUELETO: los puertos son el contrato acordado, no cambiarlos sin
 * acordarlo con todo el equipo. Reemplazar los assign por la lógica real.
 */

`default_nettype none

module synchronizer (
    input  wire clk,       // Reloj del sistema
    input  wire rst_n,     // Reset activo en bajo
    input  wire sck_in,    // SCK crudo   (pin ui_in[0])
    input  wire mosi_in,   // MOSI crudo  (pin ui_in[1])
    input  wire csn_in,    // CS_n crudo  (pin ui_in[2])
    output wire mosi,      // MOSI sincronizado
    output wire csn,       // CS_n sincronizado; 1 tras el reset
    output wire sck_rise,  // Pulso de un ciclo: SCK acaba de subir
    output wire sck_fall   // Pulso de un ciclo: SCK acaba de bajar
);

  // Fila SCK: FF1 -> FF2 (ahora) -> FF3 (antes)
  reg sck_ff1, sck_ff2, sck_ff3;
  // Fila MOSI: FF1 -> FF2
  reg mosi_ff1, mosi_ff2;
  // Fila CS_n: FF1 -> FF2 (reset en 1)
  reg csn_ff1, csn_ff2;

  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      sck_ff1  <= 1'b0;
      sck_ff2  <= 1'b0;
      sck_ff3  <= 1'b0;
      mosi_ff1 <= 1'b0;
      mosi_ff2 <= 1'b0;
      csn_ff1  <= 1'b1;  // CS inactivo tras el reset
      csn_ff2  <= 1'b1;
    end else begin
      sck_ff1  <= sck_in;
      sck_ff2  <= sck_ff1;
      sck_ff3  <= sck_ff2;
      mosi_ff1 <= mosi_in;
      mosi_ff2 <= mosi_ff1;
      csn_ff1  <= csn_in;
      csn_ff2  <= csn_ff1;
    end
  end

  // Detector de flancos (combinacional): compara antes (FF3) con ahora (FF2)
  assign sck_rise = ~sck_ff3 &  sck_ff2;
  assign sck_fall =  sck_ff3 & ~sck_ff2;

  // Salidas hacia el esclavo SPI
  assign mosi = mosi_ff2;
  assign csn  = csn_ff2;

endmodule
