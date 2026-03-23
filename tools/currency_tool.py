import httpx
import json
from fastmcp import FastMCP

def register_listCurrencies_tools(mcp: FastMCP) -> None:
    """Register all listCurrencies-related tools with the MCP server."""

    @mcp.tool()
    async def listCurrencies():
        """
        Lists all foreign currencies available for conversion in ISO 4217 currency code format
        
        Returns:
            foreign currency codes list
        """
        r = httpx.get("https://bcd-api-dca-ipa.cbsa-asfc.cloud-nuage.canada.ca/exchange-rate-lambda/exchange-rates")
        rates = json.loads(r.text)["ForeignExchangeRates"]
        currencies = [x['FromCurrency']['Value'] for x in rates] 
        return sorted(currencies)
    