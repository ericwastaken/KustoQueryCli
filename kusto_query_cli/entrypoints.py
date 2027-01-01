import asyncio


def csv_main():
    from kusto_query_cli.cli.runner import main
    main("csv")


def stdio_main():
    from kusto_query_cli.mcp.server import run
    asyncio.run(run())
