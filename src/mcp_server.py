import asyncio
import json
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
from expense_manager import ExpenseManager

class ExpenseMCPServer:
    # MCP Server for Expense Tracking
    
    def __init__(self, csv_path: str):
        self.expense_manager = ExpenseManager(csv_path)
        self.server = Server("expense-tracker")
        self.setup_tools()
    
    def setup_tools(self):
        # Register all MCP tools
        
        @self.server.list_tools()
        async def list_tools() -> list[Tool]:
            return [
                Tool(
                    name="get_expenses",
                    description="Retrieve expenses, optionally filtered by date range",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "start_date": {
                                "type": "string",
                                "description": "Start date (YYYY-MM-DD)"
                            },
                            "end_date": {
                                "type": "string",
                                "description": "End date (YYYY-MM-DD)"
                            }
                        }
                    }
                ),
                Tool(
                    name="filter_by_category",
                    description="Filter expenses by category (Groceries, Dining, Transportation, Shopping)",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "category": {
                                "type": "string",
                                "description": "Category to filter by"
                            }
                        },
                        "required": ["category"]
                    }
                ),
                Tool(
                    name="calculate_totals",
                    description="Calculate spending totals with optional filters",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "category": {"type": "string"},
                            "start_date": {"type": "string"},
                            "end_date": {"type": "string"}
                        }
                    }
                ),
                Tool(
                    name="find_duplicates",
                    description="Find potential duplicate transactions",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "threshold_hours": {
                                "type": "number",
                                "default": 24,
                                "description": "Time window in hours"
                            }
                        }
                    }
                ),
                Tool(
                    name="get_spending_patterns",
                    description="Analyze overall spending patterns and trends",
                    inputSchema={
                        "type": "object",
                        "properties": {}
                    }
                )
            ]
        
        @self.server.call_tool()
        async def call_tool(name: str, arguments: dict) -> list[TextContent]:
            # Handle tool calls
            try:
                if name == "get_expenses":
                    result = self.expense_manager.get_expenses(
                        arguments.get("start_date"),
                        arguments.get("end_date")
                    )
                elif name == "filter_by_category":
                    result = self.expense_manager.filter_by_category(
                        arguments["category"]
                    )
                elif name == "calculate_totals":
                    result = self.expense_manager.calculate_totals(
                        arguments.get("category"),
                        arguments.get("start_date"),
                        arguments.get("end_date")
                    )
                elif name == "find_duplicates":
                    result = self.expense_manager.find_duplicates(
                        arguments.get("threshold_hours", 24)
                    )
                elif name == "get_spending_patterns":
                    result = self.expense_manager.get_spending_patterns()
                else:
                    raise ValueError(f"Unknown tool: {name}")
                
                return [TextContent(
                    type="text",
                    text=json.dumps(result, indent=2, default=str)
                )]
            
            except Exception as e:
                return [TextContent(
                    type="text",
                    text=f"Error: {str(e)}"
                )]
    
    async def run(self):
        # Start the MCP server
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                self.server.create_initialization_options()
            )

if __name__ == "__main__":
    import sys
    csv_path = sys.argv[1] if len(sys.argv) > 1 else "data/expenses.csv"
    server = ExpenseMCPServer(csv_path)
    asyncio.run(server.run())