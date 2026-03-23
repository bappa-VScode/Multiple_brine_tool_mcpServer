from fastmcp import FastMCP
from starlette.responses import JSONResponse
import uvicorn
from tools.brine_tools import register_brine_tools
from tools.currency_tool import register_listCurrencies_tools

# FastMCP server configuration
mcp = FastMCP("pyres-mcp")

# Register tools
register_brine_tools(mcp)
register_listCurrencies_tools(mcp)

# Add health check endpoint for Azure Container Apps
@mcp.custom_route("/health", methods=["GET"])
async def health_check(request):
    return JSONResponse({"status": "healthy", "service": "mcp-server"})

# Create a Starlette ASGI web application for uvicorn to serve
app = mcp.http_app()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

# mcp.run()
