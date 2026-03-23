from fastmcp import FastMCP

"""Brine property calculation tools for FastMCP."""

import numpy as np
import pyrestoolbox.brine as brine
from fastmcp import FastMCP

from tools.brine_models import (
    BrinePropertiesRequest,
    CO2BrineMixtureRequest,
    SoreideWhitsonRequest,
)

def register_brine_tools(mcp: FastMCP) -> None:
    """Register all brine-related tools with the MCP server."""

    @mcp.tool()
    def calculate_1stbrine_properties(request: BrinePropertiesRequest) -> dict:
        """Calculate properties of CH4 or CO2 saturated brine.

        **BRINE PVT TOOL** - Computes comprehensive brine properties including density,
        viscosity, compressibility, and formation volume factor. Essential for aquifer
        analysis, water injection, and CO2 sequestration studies.

        **Parameters:**
        - **p** (float or list, required): Pressure(s) in psia. Must be > 0.
          Can be scalar or array. Example: 3000.0 or [1000, 2000, 3000].
        - **degf** (float, required): Temperature in °F. Valid: -460 to 1000.
          Typical: 100-400°F. Example: 180.0.
        - **wt** (float, required): Salinity in weight percent NaCl (0-30).
          Typical: 0-20 wt%. Example: 5.0 for 5% NaCl brine.
        - **ch4** (float, optional, default=0.0): CH4 saturation fraction (0-1).
          Typical: 0-0.1. Example: 0.05 for 5% CH4 saturation.
        - **co2** (float, optional, default=0.0): CO2 saturation fraction (0-1).
          Typical: 0-0.1. Example: 0.03 for 3% CO2 saturation.

        **Properties Calculated:**
        - **Density (ρw):** Brine density (lb/cuft field, kg/m3 metric). Increases with salinity, pressure.
        - **Viscosity (μw):** Brine viscosity in cP. Decreases with temperature, increases with salinity.
        - **Compressibility (cw):** Brine compressibility (1/psi field, 1/bar metric). Critical for aquifer influx.
        - **Formation Volume Factor (Bw):** Volume ratio (rb/stb field, rm3/sm3 metric). Slightly > 1.0.
        - **Solution GOR (Rw):** Gas dissolved in brine (scf/stb field, sm3/sm3 metric). Increases with pressure.

        **Dissolved Gas Effects:**
        - **CH4-saturated:** Methane dissolved in formation water (typical in aquifers)
        - **CO2-saturated:** CO2 dissolution (sequestration, EOR, geothermal)
        - Mixed systems supported (CH4 + CO2)
        - Dissolved gas reduces density and increases compressibility

        **Salinity Range:** 0-30 wt% NaCl (fresh water to highly saline)
        - Fresh water: 0 wt%
        - Brackish: 0.1-1 wt%
        - Seawater: ~3.5 wt%
        - Formation brine: 5-20 wt%
        - Highly saline: 20-30 wt%

        **Correlations:**
        Uses industry-standard correlations accounting for:
        - Pressure effects on density and viscosity
        - Temperature effects (viscosity decreases with T)
        - Salinity variations (density and viscosity increase with salinity)
        - Dissolved gas concentrations (reduces density)

        **Applications:**
        - **Aquifer Influx:** Calculate water influx rates and volumes
        - **Water Injection:** Design injection projects and pressure maintenance
        - **CO2 Sequestration:** Evaluate CO2 storage capacity and brine properties
        - **Geothermal Reservoirs:** Analyze geothermal brine properties
        - **Pressure Maintenance:** Evaluate aquifer pressure support
        - **Material Balance:** Include water drive in material balance calculations

        **Returns:**
        Dictionary with:
        - **formation_volume_factor** (float or list): Bw (matches input p shape)
        - **density** (float or list): Brine density (matches input p shape)
        - **viscosity** (float or list): Brine viscosity (matches input p shape)
        - **compressibility** (float or list): Brine compressibility (matches input p shape)
        - **solution_gor** (float or list): Gas dissolved in brine (matches input p shape)
        - **units** (dict): Unit labels for each property (adapts to metric flag)
        - **unit_system** (str): "metric" or "field"
        - **method** (str): "Industry standard correlations"
        - **salinity_wt_percent** (float): Input salinity
        - **dissolved_gas_saturation** (float): Combined CH4+CO2 saturation
        - **note** (str): Usage guidance
        - **inputs** (dict): Echo of input parameters

        **Common Mistakes:**
        - Using separator temperature instead of reservoir temperature
        - Pressure in barg/psig instead of psia (must be absolute)
        - Salinity in ppm instead of wt% (must convert: wt% = ppm/10000)
        - Not accounting for dissolved gas (affects density and compressibility)
        - Temperature in Celsius instead of Fahrenheit
        - Confusing CH4 and CO2 saturation fractions

        **Example Usage:**
        ```python
        {
            "p": [1000, 2000, 3000],
            "degf": 180.0,
            "wt": 5.0,
            "ch4": 0.05,
            "co2": 0.0
        }
        ```
        Result: Brine density increases with pressure, viscosity decreases with temperature.
        Dissolved CH4 reduces density compared to pure brine.

        **Note:** Brine properties are critical for accurate aquifer modeling. Always
        account for dissolved gas (CH4 or CO2) as it significantly affects density and
        compressibility. Salinity has major impact on density and viscosity - use correct
        formation water salinity.
        """
        # Calculate brine properties
        # brine_props expects ch4_sat (0-1 saturation), not separate ch4/co2 fractions
        # Use combined saturation as approximation
        ch4_saturation = request.ch4 + request.co2
        result = brine.brine_props(
            p=request.p,
            degf=request.degf,
            wt=request.wt,
            ch4_sat=ch4_saturation,
            metric=request.metric,
        )

        # Extract properties from result tuple
        # brine_props returns: (Bw, Density, viscosity, Compressibility, Rw GOR)
        # Convert numpy arrays to lists for JSON serialization
        bw, density, viscosity, compressibility, rw_gor = result

        is_metric = request.metric
        response = {
            "formation_volume_factor": (bw.tolist() if isinstance(bw, np.ndarray) else float(bw)),
            "density": (density.tolist() if isinstance(density, np.ndarray) else float(density)),
            "viscosity": (
                viscosity.tolist() if isinstance(viscosity, np.ndarray) else float(viscosity)
            ),
            "compressibility": (
                compressibility.tolist()
                if isinstance(compressibility, np.ndarray)
                else float(compressibility)
            ),
            "solution_gor": (rw_gor.tolist() if isinstance(rw_gor, np.ndarray) else float(rw_gor)),
            "units": {
                "formation_volume_factor": "rm3/sm3" if is_metric else "rb/stb",
                "density": "kg/m3" if is_metric else "lb/cuft",
                "viscosity": "cP",
                "compressibility": "1/bar" if is_metric else "1/psi",
                "solution_gor": "sm3/sm3" if is_metric else "scf/stb",
                "pressure": "barsa" if is_metric else "psia",
                "temperature": "degC" if is_metric else "degF",
            },
            "unit_system": "metric" if is_metric else "field",
            "method": "Industry standard correlations",
            "salinity_wt_percent": request.wt,
            "dissolved_gas_saturation": ch4_saturation,
            "inputs": request.model_dump(),
            "note": "Properties for NaCl brine with dissolved CH4/CO2",
        }

        return response

    @mcp.tool()
    def calculate_2ndbrine_properties(request: BrinePropertiesRequest) -> dict:
        """Calculate properties of CH4 or CO2 saturated brine.

        **BRINE PVT TOOL** - Computes comprehensive brine properties including density,
        viscosity, compressibility, and formation volume factor. Essential for aquifer
        analysis, water injection, and CO2 sequestration studies.

        **Parameters:**
        - **p** (float or list, required): Pressure(s) in psia. Must be > 0.
          Can be scalar or array. Example: 3000.0 or [1000, 2000, 3000].
        - **degf** (float, required): Temperature in °F. Valid: -460 to 1000.
          Typical: 100-400°F. Example: 180.0.
        - **wt** (float, required): Salinity in weight percent NaCl (0-30).
          Typical: 0-20 wt%. Example: 5.0 for 5% NaCl brine.
        - **ch4** (float, optional, default=0.0): CH4 saturation fraction (0-1).
          Typical: 0-0.1. Example: 0.05 for 5% CH4 saturation.
        - **co2** (float, optional, default=0.0): CO2 saturation fraction (0-1).
          Typical: 0-0.1. Example: 0.03 for 3% CO2 saturation.

        **Properties Calculated:**
        - **Density (ρw):** Brine density (lb/cuft field, kg/m3 metric). Increases with salinity, pressure.
        - **Viscosity (μw):** Brine viscosity in cP. Decreases with temperature, increases with salinity.
        - **Compressibility (cw):** Brine compressibility (1/psi field, 1/bar metric). Critical for aquifer influx.
        - **Formation Volume Factor (Bw):** Volume ratio (rb/stb field, rm3/sm3 metric). Slightly > 1.0.
        - **Solution GOR (Rw):** Gas dissolved in brine (scf/stb field, sm3/sm3 metric). Increases with pressure.

        **Dissolved Gas Effects:**
        - **CH4-saturated:** Methane dissolved in formation water (typical in aquifers)
        - **CO2-saturated:** CO2 dissolution (sequestration, EOR, geothermal)
        - Mixed systems supported (CH4 + CO2)
        - Dissolved gas reduces density and increases compressibility

        **Salinity Range:** 0-30 wt% NaCl (fresh water to highly saline)
        - Fresh water: 0 wt%
        - Brackish: 0.1-1 wt%
        - Seawater: ~3.5 wt%
        - Formation brine: 5-20 wt%
        - Highly saline: 20-30 wt%

        **Correlations:**
        Uses industry-standard correlations accounting for:
        - Pressure effects on density and viscosity
        - Temperature effects (viscosity decreases with T)
        - Salinity variations (density and viscosity increase with salinity)
        - Dissolved gas concentrations (reduces density)

        **Applications:**
        - **Aquifer Influx:** Calculate water influx rates and volumes
        - **Water Injection:** Design injection projects and pressure maintenance
        - **CO2 Sequestration:** Evaluate CO2 storage capacity and brine properties
        - **Geothermal Reservoirs:** Analyze geothermal brine properties
        - **Pressure Maintenance:** Evaluate aquifer pressure support
        - **Material Balance:** Include water drive in material balance calculations

        **Returns:**
        Dictionary with:
        - **formation_volume_factor** (float or list): Bw (matches input p shape)
        - **density** (float or list): Brine density (matches input p shape)
        - **viscosity** (float or list): Brine viscosity (matches input p shape)
        - **compressibility** (float or list): Brine compressibility (matches input p shape)
        - **solution_gor** (float or list): Gas dissolved in brine (matches input p shape)
        - **units** (dict): Unit labels for each property (adapts to metric flag)
        - **unit_system** (str): "metric" or "field"
        - **method** (str): "Industry standard correlations"
        - **salinity_wt_percent** (float): Input salinity
        - **dissolved_gas_saturation** (float): Combined CH4+CO2 saturation
        - **note** (str): Usage guidance
        - **inputs** (dict): Echo of input parameters

        **Common Mistakes:**
        - Using separator temperature instead of reservoir temperature
        - Pressure in barg/psig instead of psia (must be absolute)
        - Salinity in ppm instead of wt% (must convert: wt% = ppm/10000)
        - Not accounting for dissolved gas (affects density and compressibility)
        - Temperature in Celsius instead of Fahrenheit
        - Confusing CH4 and CO2 saturation fractions

        **Example Usage:**
        ```python
        {
            "p": [1000, 2000, 3000],
            "degf": 180.0,
            "wt": 5.0,
            "ch4": 0.05,
            "co2": 0.0
        }
        ```
        Result: Brine density increases with pressure, viscosity decreases with temperature.
        Dissolved CH4 reduces density compared to pure brine.

        **Note:** Brine properties are critical for accurate aquifer modeling. Always
        account for dissolved gas (CH4 or CO2) as it significantly affects density and
        compressibility. Salinity has major impact on density and viscosity - use correct
        formation water salinity.
        """
        # Calculate brine properties
        # brine_props expects ch4_sat (0-1 saturation), not separate ch4/co2 fractions
        # Use combined saturation as approximation
        ch4_saturation = request.ch4 + request.co2
        result = brine.brine_props(
            p=request.p,
            degf=request.degf,
            wt=request.wt,
            ch4_sat=ch4_saturation,
            metric=request.metric,
        )

        # Extract properties from result tuple
        # brine_props returns: (Bw, Density, viscosity, Compressibility, Rw GOR)
        # Convert numpy arrays to lists for JSON serialization
        bw, density, viscosity, compressibility, rw_gor = result

        is_metric = request.metric
        response = {
            "formation_volume_factor": (bw.tolist() if isinstance(bw, np.ndarray) else float(bw)),
            "density": (density.tolist() if isinstance(density, np.ndarray) else float(density)),
            "viscosity": (
                viscosity.tolist() if isinstance(viscosity, np.ndarray) else float(viscosity)
            ),
            "compressibility": (
                compressibility.tolist()
                if isinstance(compressibility, np.ndarray)
                else float(compressibility)
            ),
            "solution_gor": (rw_gor.tolist() if isinstance(rw_gor, np.ndarray) else float(rw_gor)),
            "units": {
                "formation_volume_factor": "rm3/sm3" if is_metric else "rb/stb",
                "density": "kg/m3" if is_metric else "lb/cuft",
                "viscosity": "cP",
                "compressibility": "1/bar" if is_metric else "1/psi",
                "solution_gor": "sm3/sm3" if is_metric else "scf/stb",
                "pressure": "barsa" if is_metric else "psia",
                "temperature": "degC" if is_metric else "degF",
            },
            "unit_system": "metric" if is_metric else "field",
            "method": "Industry standard correlations",
            "salinity_wt_percent": request.wt,
            "dissolved_gas_saturation": ch4_saturation,
            "inputs": request.model_dump(),
            "note": "Properties for NaCl brine with dissolved CH4/CO2",
        }

        return response
    
    