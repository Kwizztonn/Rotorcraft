"""Equation registry, number formatting and the formulation panel of the deck."""

from collections.abc import Sequence
from typing import Any

from rotorcraft.app.deck_kit import GREY, NAVY, DeckKit
from rotorcraft.common.units import m_s_to_kt

__all__ = ["equation_registry", "f0", "f1", "f2", "kt", "panel"]

Data = dict[str, Any]


def f0(x: float) -> str:
    """Format with thousands separator and no decimals."""
    return f"{x:,.0f}"


def f1(x: float) -> str:
    """Format with one decimal."""
    return f"{x:,.1f}"


def f2(x: float) -> str:
    """Format with two decimals."""
    return f"{x:,.2f}"


def kt(speed_m_s: float) -> str:
    """Speed in knots with one decimal."""
    return f"{m_s_to_kt(speed_m_s):.1f}"


def equation_registry(d: Data) -> dict[str, str]:
    """LaTeX of every equation shown in the deck (subset common to texmath and mathtext)."""
    h = d["hover"]
    q_top = d["drivetrain"]["mast_torque_top_nm"] / 1000.0
    slope = (
        d["fuel_study"]["flow_plus_1pct"]["margin_kg"] - d["fuel_study"]["reference"]["margin_kg"]
    )
    return {
        "dvalue": r"D = R + \sqrt{(\ell_{TR} + R_{TR})^2 + y_{TR}^2}",
        "kd": r"k_D = \overline{D/d_{MR}} = 1.207",
        "dl": r"DL = \frac{W}{\pi R^2}",
        "rho": r"\rho = \frac{p}{R_{air}\,(T_{ISA} + 15\,\mathrm{K})}",
        "mto": r"\mathrm{MGW} = m_E(\mathrm{MGW}) + m_{crew} + n_{pax}\,m_{pax} + m_F",
        "margin": r"\Delta m_{res} = m_F - (m_{trip} + m_{alt} + m_{fin}) = 0",
        "fixed": r"\mathrm{MGW}_{k+1} = \mathrm{MGW}_k - \Delta m_{res}(\mathrm{MGW}_k)",
        "gear": r"m_{gear} = 0.0325 \cdot 1.08 \cdot 1.14\,\mathrm{MGW}",
        "me": r"m_E = \sum_{i=1}^{12} m_i = \mathrm{MGW} - m_{payload} - m_F",
        "cg": r"x_{CG} = \frac{\sum m_i x_i}{\sum m_i}",
        "afdd83": r"W_{gb} = 57.72\,P^{0.8195} f_Q^{0.068} N_{gb}^{0.0663} \left(\frac{N_{eng}}{1000}\right)^{0.0369} N_{MR}^{-0.6379}",
        "afdd82": r"W_{ds} = 1.166\,Q^{0.3828} x_{hub}^{1.0455} N_{ds}^{0.3909} (0.01 f_P)^{0.2693}",
        "lecture_tx": r"W_{tr}\,[\mathrm{kg}] = 0.3507\,P\,[\mathrm{kW}] - 106.31",
        "fraction": r"\phi_{prop} = \frac{m_{eng} + m_{drive}}{\mathrm{MGW}}",
        "torque": r"Q = \frac{P}{\Omega},\quad i = \frac{N_{in}}{N_{out}}",
        "mast_q": rf"Q_{{MR}} = \frac{{(P_{{TOP}} - P_{{acc}})\,\eta}}{{\Omega_{{MR}}}} = {q_top:.0f}\ \mathrm{{kN\,m}}",
        "burn": r"\Delta m_F = \dot{m}_F(P)\,\Delta t",
        "ff": r"\dot{m}_F = 95 + 0.29\,P_{inst}\quad [\mathrm{kg/h},\ \mathrm{kW}]",
        "roc": r"V_c = \frac{(P_{MCP} - P_{level})\,\eta}{1.12\,m g}",
        "sfc": r"\mathrm{SFC} = \frac{\dot{m}_F}{P} = 0.29 + \frac{95}{P}",
        "sens": rf"\frac{{\partial \Delta m_{{res}}}}{{\partial s}} = {slope:.1f}\ \mathrm{{kg}}\ \mathrm{{per}}\ 1\,\%",
        "sr": r"SR = \frac{V}{\dot{m}_F}",
        "vlrc": r"SR(V_{LRC}) = 0.99\,SR_{max},\quad V_{LRC} > V_{BR}",
        "vbe": r"V_{BE} = \arg\min\,\dot{m}_F = \arg\min\,P = V_y",
        "pideal": r"P_{ideal} = \frac{T^{3/2}}{\sqrt{2\rho A}}",
        "sigma": r"\sigma_e = \frac{N_b\,c_e}{\pi R}",
        "bemt": r"dT = 4\pi\rho F v_i^2\,r\,dr = \frac{1}{2}\rho U^2 N_b c\,(C_l\cos\phi - C_d\sin\phi)\,dr",
        "ctcp": r"C_T = \frac{T}{\rho A (\Omega R)^2},\quad C_P = \frac{P}{\rho A (\Omega R)^3}",
        "notes_cp": r"C_P = \frac{\kappa C_T^{3/2}}{\sqrt{2}} + \frac{\sigma C_{d0}}{8}",
        "fm": r"FM = \frac{C_T^{3/2}/\sqrt{2}}{C_P}",
        "twist": r"\theta(x) = \theta_{0.75} + \theta_{tw}\,(x - 0.75)",
        "ce": r"c_e = 3\int_0^1 c(x)\,x^2\,dx",
        "ideal_c": r"c_{ideal}(x) = \frac{c_{tip}}{x}",
        "mu": r"\mu = \frac{V}{\Omega R},\quad v_i = \frac{T}{2\rho A\sqrt{V^2 + v_i^2}}",
        "perf": r"P = \kappa T v_i + \frac{\sigma C_{d0}}{8}(1 + K\mu^2)\rho A (\Omega R)^3 + \frac{1}{2}\rho f V^3",
        "pinst": r"P_{inst} = \frac{P_{MR} + P_{TR}}{0.97} + 45\ \mathrm{kW}",
        "stall_f": r"f = \frac{C_l}{C_{l,max}(M)} \leq 1",
        "ctsig": rf"\frac{{C_T}}{{\sigma}} = {h['ct_sigma']:.3f}\ \mathrm{{(hover)}}",
        "ttr": r"T_{TR} = \frac{Q_{MR} + N_{wind}}{\ell_{TR}}",
        "tmax": r"T_{max} = \left(\frac{C_T}{\sigma}\right)_{max} \sigma \rho A_{TR} (\Omega R)_{TR}^2 \propto R_{TR}^3",
        "margin_y": r"\Delta T = \eta\,T_{max} - T_{TR},\quad \eta = 0.75",
        "ndarc_tr": r"R_{TR} = R\,(0.1348 + 0.0071\,W/A)",
        "tilt": r"\theta_{mast} \approx \tan^{-1}\frac{D}{W} = \tan^{-1}\frac{\rho V^2 f}{2W}",
        "kbeta": r"K_\beta = \frac{N_b}{2}\,e R\,\Omega^2 S_\beta,\quad S_\beta = \frac{m_b R (1 - e)}{2}",
        "beta": r"\beta_{req} = \beta_{force} - \theta_{mast} + \frac{M_{CG}}{K_\beta}",
        "ratings": r"P_{TOP} = 1.10\,P_{MCP},\quad P_{OEI} = 1.37\,P_{MCP}",
        "install": r"P_{inst} = P_{cat}\,(1 - 0.045) \cdot 0.96",
        "static": r"P_{inst}(m_{lim}, V) = P_{OEI,30s}",
        "preq": r"P_{req} = P_{level}(m, V) + k\,m g\,w + m V \dot{V}",
        "erotor": r"\frac{dE_R}{dt} = P_{av} - P_{req},\quad E_R = \frac{1}{2} I \Omega^2",
        "nr": r"n_R = \sqrt{E_R/E_{R0}} \geq 0.90,\quad w_{td} \leq 0.9144\ \mathrm{m/s}",
        "droop": r"I\,\Omega\,\frac{d\Omega}{dt} = P_{OEI} - P_{TOP}\left(\frac{\Omega}{\Omega_0}\right)^k",
        "ireq": r"I_{req} = \frac{2\,\Delta P\,t}{\Omega_0^2\,(1 - 0.9^2)}\quad (k = 0)",
        "ib": r"I_b = \int_{x_0 R}^{R} m\,r^2\,dr = \frac{m_b R^2 (1 + x_0 + x_0^2)}{3}",
        "nub": r"\nu_\beta = \sqrt{1 + \frac{3e}{2(1-e)}},\quad \nu_\zeta = \sqrt{\frac{3e}{2(1-e)}}",
        "lock": r"\gamma = \frac{\rho\,a\,c\,R^4}{I_b}",
        "bag": r"V_{bag} = 16 \times 0.08\ \mathrm{m^3} \times 1.15 = 1.47\ \mathrm{m^3}",
        "tank": rf"V_{{tank}} = \frac{{m_F}}{{\rho_F}} = {d['tank_l']:.0f}\ \mathrm{{L}}",
        "sorties": r"n_{sort} = \lceil 200 / n_{pax} \rceil",
        "day": r"i\,t_1 + j\,t_2 \leq 12\ \mathrm{h},\quad t = t_{block} + 40\ \mathrm{min}",
    }


def panel(
    kit: DeckKit,
    slide: object,
    x: float,
    y: float,
    w: float,
    equations: Sequence[str],
    symbols: Sequence[str],
    reading: str,
    eq_size: float = 15,
) -> None:
    """Right-hand 'Formulation / Interpretation' column."""
    kit.text(slide, x, y, w, 0.3, ["Formulation"], size=13, color=GREY)
    y = kit.equations(slide, x, y + 0.36, equations, size=eq_size)
    if symbols:
        kit.text(
            slide,
            x,
            y,
            w,
            0.2 + 0.24 * len(symbols),
            list(symbols),
            size=11,
            bold=False,
            color=GREY,
            space_after=2,
        )
        y += 0.08 + 0.255 * len(symbols)
    kit.text(slide, x, y + 0.05, w, 0.3, ["Interpretation"], size=13, color=GREY)
    kit.text(slide, x, y + 0.38, w, 1.5, [reading], size=13, bold=False, color=NAVY)
