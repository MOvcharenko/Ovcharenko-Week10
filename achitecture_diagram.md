┌─────────────────────────────────────────────────────────────┐
│                         User Query                           │
│          "How much did I spend on groceries?"                │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│                    Bridge (bridge.py)                        │
│  • Intent Recognition (pattern matching)                     │
│  • Query → Tool mapping                                      │
│  • Response formatting                                       │
└───────────┬─────────────────────────────┬───────────────────┘
            │                             │
            ▼                             ▼
┌───────────────────────┐     ┌─────────────────────────────┐
│   Ollama (TinyLlama)  │     │  Custom MCP Server          │
│   • NL Understanding  │     │  (expense_manager.py)       │
│   • Response Gen      │     │  • calculate_totals()       │
│   • Summarization     │     │  • filter_by_category()     │
└───────────────────────┘     │  • get_expenses()           │
                              │  • find_duplicates()        │
                              │  • get_spending_patterns()  │
                              └──────────┬──────────────────┘
                                         │
                                         ▼
                              ┌─────────────────────────────┐
                              │   CSV Data Source           │
                              │   (expenses.csv)            │
                              │   • date, merchant, amount  │
                              │   • category, payment       │
                              └─────────────────────────────┘