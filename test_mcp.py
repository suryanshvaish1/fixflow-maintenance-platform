import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    server = StdioServerParameters(
        command=r"C:\Users\surya\OneDrive\fixflow-python\.venv\Scripts\python.exe",
        args=[
            r"C:\Users\surya\OneDrive\fixflow-python\mcp_server.py"
        ],
        env={
            "DATABASE_FILE": r"C:\Users\surya\OneDrive\fixflow-python\data\fixflow.db"
        }
    )

    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            result = await session.list_tools()

            print("MCP CONNECTION SUCCESSFUL")

            for tool in result.tools:
                print("-", tool.name)


asyncio.run(main())