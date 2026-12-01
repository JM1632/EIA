# SPDX-License-Identifier: Apache-2.0
#
# Test del prescaler (Subgrupo 1)
#
# Contrato:
#   - tick vale 1 durante un ciclo cada presc + 1 ciclos de clk.
#   - Con presc = 0, tick vale 1 siempre.
#   - El comparador es >= : si presc baja mientras la cuenta va por un valor
#     mayor, el siguiente tick llega enseguida (no 65 536 ciclos después).
#   - en (CTRL[7]): con en = 0 tick vale 0 y la cuenta se queda en 0. Al
#     habilitar, la cuenta arranca desde 0: el primer tick llega en el mismo
#     punto que si se acabara de soltar el reset.
#
# Las entradas se cambian y las salidas se leen en el flanco de BAJADA de clk,
# a mitad de ciclo, cuando todas las señales están estables.

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, Timer

CLK_NS = 100  # 10 MHz


async def iniciar(dut, presc, en=1):
    """Arranca el reloj, aplica el reset y lo suelta en un flanco de bajada."""
    cocotb.start_soon(Clock(dut.clk, CLK_NS, unit="ns").start())
    dut.presc.value = presc
    dut.en.value = en
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 5)
    await FallingEdge(dut.clk)
    dut.rst_n.value = 1


async def capturar_tick(dut, ciclos):
    """Lee tick en cada flanco de bajada y devuelve la lista de valores (0/1)."""
    muestras = []
    for _ in range(ciclos):
        await FallingEdge(dut.clk)
        muestras.append(int(dut.tick.value))
    return muestras


def intervalos(muestras):
    """Distancia, en ciclos, entre cada tick y el siguiente."""
    pos = [i for i, v in enumerate(muestras) if v]
    return [b - a for a, b in zip(pos, pos[1:])]


@cocotb.test()
async def test_reset(dut):
    """Durante el reset tick debe valer 0 (aunque en = 1 y presc = 0)."""
    cocotb.start_soon(Clock(dut.clk, CLK_NS, unit="ns").start())
    dut.presc.value = 0
    dut.en.value = 1
    dut.rst_n.value = 0
    for _ in range(5):
        await FallingEdge(dut.clk)
        assert int(dut.tick.value) == 0, "tick debe ser 0 mientras rst_n = 0"


@cocotb.test()
async def test_presc_cero(dut):
    """Con presc = 0, tick vale 1 en todos los ciclos."""
    await iniciar(dut, 0)
    muestras = (await capturar_tick(dut, 30))[3:]
    assert all(muestras), f"con presc = 0 tick debe valer 1 siempre, se leyó {muestras}"


@cocotb.test()
async def test_periodo(dut):
    """Un tick cada presc + 1 ciclos, y cada tick dura un solo ciclo."""
    for presc in [1, 2, 3, 7, 100]:
        await iniciar(dut, presc)
        muestras = await capturar_tick(dut, (presc + 1) * 6 + 5)
        ints = intervalos(muestras)
        assert len(ints) >= 4, f"presc = {presc}: se esperaban al menos 5 ticks, hubo {len(ints) + 1}"
        assert all(d == presc + 1 for d in ints), \
            f"presc = {presc}: los ticks deben estar separados {presc + 1} ciclos, se midió {ints}"
        dut._log.info(f"presc = {presc}: OK, un tick cada {presc + 1} ciclos")


@cocotb.test()
async def test_presc_16_bits(dut):
    """presc usa los 16 bits (PRESC_H también cuenta)."""
    presc = 300  # 0x012C: necesita el byte alto
    await iniciar(dut, presc)
    ints = intervalos(await capturar_tick(dut, (presc + 1) * 4 + 5))
    assert len(ints) >= 2 and all(d == presc + 1 for d in ints), \
        f"presc = {presc}: se esperaba un tick cada {presc + 1} ciclos, se midió {ints}"


@cocotb.test()
async def test_bajar_presc(dut):
    """Si presc baja por debajo de la cuenta actual, el tick llega enseguida (comparador >=)."""
    await iniciar(dut, 1000)
    await ClockCycles(dut.clk, 600)  # la cuenta va por ~600
    await FallingEdge(dut.clk)
    dut.presc.value = 10

    muestras = await capturar_tick(dut, 3 + 11 * 4)
    primero = muestras.index(1) if 1 in muestras else None
    assert primero is not None and primero <= 2, (
        "al bajar presc de 1000 a 10 con la cuenta en ~600, el siguiente tick debe "
        "llegar en 1 o 2 ciclos. ¿El comparador usa == en vez de >=?"
    )
    ints = intervalos(muestras)
    assert all(d == 11 for d in ints), f"después del cambio: un tick cada 11 ciclos, se midió {ints}"


@cocotb.test()
async def test_deshabilitado(dut):
    """Con en = 0 no hay ningún tick, sea cual sea presc."""
    await iniciar(dut, 0, en=0)
    for presc in [0, 1, 5]:
        dut.presc.value = presc
        muestras = await capturar_tick(dut, 40)
        assert not any(muestras),             f"presc = {presc}, en = 0: tick debe valer 0 siempre, se leyó {muestras}"


@cocotb.test()
async def test_habilitar(dut):
    """Al poner en = 1 la cuenta arranca desde 0 y los ticks salen con su periodo."""
    presc = 4
    await iniciar(dut, presc, en=0)
    await ClockCycles(dut.clk, 20)
    for vez in range(3):  # habilitar, apagar a mitad de cuenta y volver a habilitar
        await FallingEdge(dut.clk)
        dut.en.value = 1
        muestras = await capturar_tick(dut, (presc + 1) * 4 + 2)
        primero = muestras.index(1) if 1 in muestras else None
        assert primero is not None, f"vez {vez}: con en = 1 no llegó ningún tick"
        assert primero == presc, (
            f"vez {vez}: el primer tick debe llegar en la muestra {presc} (presc + 1 ciclos tras "
            f"habilitar), llegó en la {primero}. Si llega antes, ¿la cuenta no vuelve a 0 con en = 0?"
        )
        ints = intervalos(muestras)
        assert all(d == presc + 1 for d in ints),             f"vez {vez}: con en = 1 los ticks deben estar separados {presc + 1} ciclos, se midió {ints}"
        # apagar a mitad de una cuenta (2 ciclos después de un tick)
        while not int(dut.tick.value):
            await FallingEdge(dut.clk)
        await ClockCycles(dut.clk, 2)
        await FallingEdge(dut.clk)
        dut.en.value = 0
        apagado = await capturar_tick(dut, 15)
        assert not any(apagado), f"vez {vez}: tras poner en = 0 no debe haber ticks, se leyó {apagado}"


@cocotb.test()
async def test_apagar_en_marcha(dut):
    """Con presc = 0 (tick siempre 1), poner en = 0 apaga tick en el mismo ciclo."""
    await iniciar(dut, 0)
    muestras = await capturar_tick(dut, 5)
    assert all(muestras[1:]), f"con presc = 0 y en = 1 tick debe valer 1, se leyó {muestras}"
    dut.en.value = 0
    await Timer(1, unit="ns")
    assert int(dut.tick.value) == 0, "tick debe bajar en cuanto en = 0, sin esperar al reloj"
    muestras = await capturar_tick(dut, 20)
    assert not any(muestras), f"con en = 0 tick debe valer 0, se leyó {muestras}"
