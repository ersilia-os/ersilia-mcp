"""An MCP server for the Ersilia model hub, built on the official FastMCP SDK.

Creates the FastMCP instance, registers the tool/resource modules, and serves
them over stdio so that MCP clients (e.g. Claude Desktop) can spawn it as a
subprocess.
"""

from fastmcp import FastMCP
from fastmcp.server.middleware.timing import DetailedTimingMiddleware

from ersilia_mcp.tools import (
    close,
    delete,
    fetch,
    generate_inputs,
    predict,
    search,
    serve,
)
from ersilia_mcp.tools.isaura import (
    isaura_inspect,
    isaura_persist,
    isaura_reader,
    isaura_remove,
    isaura_writer,
)
from ersilia_mcp.utils.logging import logger
from ersilia_mcp.utils.stdio_guard import StdoutGuard

mcp = FastMCP("ersilia-mcp")
# Log how long every tool call takes (e.g. "Tool 'predict' completed in 812.40ms")
# to our own logger, so durations land in ~/eos/mcp/logs and on stderr.
mcp.add_middleware(DetailedTimingMiddleware(logger=logger))
# Ersilia prints to stdout, which is the protocol channel over stdio.
mcp.add_middleware(StdoutGuard())
close.register(mcp)
delete.register(mcp)
fetch.register(mcp)
generate_inputs.register(mcp)
predict.register(mcp)
search.register(mcp)
serve.register(mcp)
isaura_reader.register(mcp)
isaura_inspect.register(mcp)
isaura_writer.register(mcp)
isaura_persist.register(mcp)
isaura_remove.register(mcp)


def main() -> None:
    """Run the MCP server over stdio."""
    logger.success("Starting Ersilia MCP server over stdio")
    mcp.run()


if __name__ == "__main__":
    main()
