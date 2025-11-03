import ollama
import json
import sys
import os
sys.path.append(os.path.dirname(__file__))
from expense_manager import ExpenseManager

class OllamaMCPBridge:
    # Bridge between Ollama and MCP Server with actual tool execution
    
    def __init__(self, model: str = "tinyllama", csv_path: str = "data/expenses.csv"):
        self.model = model
        self.expense_manager = ExpenseManager(csv_path)
        self.conversation_history = []
        
        # Define available tools for the system prompt
        self.tools_description = """
You have access to these expense tracking tools:

1. get_expenses - Get all expenses or filter by date range
2. filter_by_category - Filter expenses by category (Groceries, Dining, Transportation, Shopping)
3. calculate_totals - Calculate spending totals with optional category filter
4. find_duplicates - Find potential duplicate transactions
5. get_spending_patterns - Analyze overall spending patterns

When answering questions, identify which tool would help and I'll execute it for you.
"""
    
    def identify_intent(self, user_message: str) -> dict:
        """Determine what the user wants and which tool to call"""
        message_lower = user_message.lower()
        
        # Pattern matching for common queries
        if "how much" in message_lower or "total" in message_lower or "spent" in message_lower:
            # Check for category
            if "groceries" in message_lower or "grocery" in message_lower:
                return {"tool": "calculate_totals", "args": {"category": "Groceries"}}
            elif "dining" in message_lower or "restaurant" in message_lower or "food" in message_lower:
                return {"tool": "calculate_totals", "args": {"category": "Dining"}}
            elif "transportation" in message_lower or "gas" in message_lower or "uber" in message_lower:
                return {"tool": "calculate_totals", "args": {"category": "Transportation"}}
            elif "shopping" in message_lower:
                return {"tool": "calculate_totals", "args": {"category": "Shopping"}}
            else:
                return {"tool": "calculate_totals", "args": {}}
        
        elif "show" in message_lower and "expenses" in message_lower:
            if "groceries" in message_lower:
                return {"tool": "filter_by_category", "args": {"category": "Groceries"}}
            elif "dining" in message_lower:
                return {"tool": "filter_by_category", "args": {"category": "Dining"}}
            else:
                return {"tool": "get_expenses", "args": {}}
        
        elif "pattern" in message_lower or "analyze" in message_lower or "breakdown" in message_lower:
            return {"tool": "get_spending_patterns", "args": {}}
        
        elif "duplicate" in message_lower:
            return {"tool": "find_duplicates", "args": {}}
        
        elif "list" in message_lower or "show all" in message_lower:
            return {"tool": "get_expenses", "args": {}}
        
        # Default: analyze spending patterns
        return {"tool": "get_spending_patterns", "args": {}}
    
    def execute_tool(self, tool_name: str, arguments: dict) -> str:
        """Execute MCP tool directly"""
        try:
            if tool_name == "get_expenses":
                result = self.expense_manager.get_expenses(
                    arguments.get("start_date"),
                    arguments.get("end_date")
                )
            elif tool_name == "filter_by_category":
                result = self.expense_manager.filter_by_category(
                    arguments["category"]
                )
            elif tool_name == "calculate_totals":
                result = self.expense_manager.calculate_totals(
                    arguments.get("category"),
                    arguments.get("start_date"),
                    arguments.get("end_date")
                )
            elif tool_name == "find_duplicates":
                result = self.expense_manager.find_duplicates(
                    arguments.get("threshold_hours", 24)
                )
            elif tool_name == "get_spending_patterns":
                result = self.expense_manager.get_spending_patterns()
            else:
                return f"Unknown tool: {tool_name}"
            
            return json.dumps(result, indent=2, default=str)
        
        except Exception as e:
            return f"Error executing tool: {str(e)}"
    
    def format_tool_result(self, tool_name: str, result_str: str) -> str:
        """Format tool results for better readability"""
        try:
            result = json.loads(result_str)
            
            if tool_name == "calculate_totals":
                if isinstance(result, dict):
                    total = result.get("total", 0)
                    count = result.get("count", 0)
                    avg = result.get("average", 0)
                    by_cat = result.get("by_category", {})
                    
                    formatted = f"Total: ${total:.2f} ({count} transactions, avg ${avg:.2f})"
                    if by_cat:
                        formatted += "\n\nBy category:"
                        for cat, amount in by_cat.items():
                            formatted += f"\n  • {cat}: ${amount:.2f}"
                    return formatted
            
            elif tool_name == "get_spending_patterns":
                formatted = "Spending Analysis:\n"
                formatted += f"\n📊 Total Spending: ${result.get('total_spending', 0):.2f}"
                formatted += f"\n💳 Average Transaction: ${result.get('average_transaction', 0):.2f}"
                
                if result.get('category_breakdown'):
                    formatted += "\n\n📁 By Category:"
                    for cat, amount in result['category_breakdown'].items():
                        formatted += f"\n  • {cat}: ${amount:.2f}"
                
                if result.get('top_merchants'):
                    formatted += "\n\n🏪 Top Merchants:"
                    for merchant, amount in list(result['top_merchants'].items())[:5]:
                        formatted += f"\n  • {merchant}: ${amount:.2f}"
                
                return formatted
            
            elif tool_name == "filter_by_category":
                if isinstance(result, list):
                    formatted = f"Found {len(result)} transactions:\n"
                    for item in result[:10]:  # Show first 10
                        formatted += f"\n  • {item.get('date', 'N/A')} | {item.get('merchant', 'N/A')}: ${item.get('amount', 0):.2f}"
                    if len(result) > 10:
                        formatted += f"\n  ... and {len(result) - 10} more"
                    return formatted
            
            # Default formatting
            return result_str
        
        except:
            return result_str
    
    def chat(self, user_message: str) -> str:
        """Main chat interface with tool execution"""
        
        # Identify what tool to call
        intent = self.identify_intent(user_message)
        tool_name = intent["tool"]
        tool_args = intent["args"]
        
        print(f"\n🔧 Calling tool: {tool_name} with args: {tool_args}")
        
        # Execute the tool
        tool_result = self.execute_tool(tool_name, tool_args)
        
        # Format the result
        formatted_result = self.format_tool_result(tool_name, tool_result)
        
        # Ask Ollama to summarize/explain the result in natural language
        system_prompt = f"""You are a helpful expense tracking assistant. 
A tool was just executed and returned this data:

{formatted_result}

Provide a friendly, conversational summary of this information. 
Be concise but informative. Use natural language."""
        
        try:
            response = ollama.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ],
                options={
                    "temperature": 0.7,
                    "num_predict": 150  # Limit response length for speed
                }
            )
            
            assistant_message = response['message']['content']
            
            # Append the formatted data for reference
            return f"{assistant_message}\n\n📋 Details:\n{formatted_result}"
        
        except Exception as e:
            # If Ollama fails, just return the formatted result
            return formatted_result

def main():
    """Main entry point"""
    print("💰 Expense Tracker Assistant (with Real Tool Calling)")
    print("=" * 60)
    
    # Initialize bridge
    csv_path = "data/expenses.csv"
    if not os.path.exists(csv_path):
        print(f"❌ Error: {csv_path} not found!")
        print("Please create the expenses.csv file first.")
        return
    
    bridge = OllamaMCPBridge(csv_path=csv_path)
    
    print("\n✅ Ready! Ask me about your expenses.")
    print("Examples:")
    print("  • How much did I spend on groceries?")
    print("  • Show me my spending patterns")
    print("  • What are my dining expenses?")
    print("  • Find duplicate transactions\n")
    
    while True:
        try:
            user_input = input("\nYou: ").strip()
            
            if not user_input:
                continue
            
            if user_input.lower() in ['exit', 'quit', 'bye']:
                print("\n👋 Goodbye!")
                break
            
            response = bridge.chat(user_input)
            print(f"\n🤖 Assistant:\n{response}")
        
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")

if __name__ == "__main__":
    main()