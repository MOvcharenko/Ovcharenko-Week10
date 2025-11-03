import pandas as pd
from datetime import datetime
from typing import List, Dict, Optional

class ExpenseManager:
    # Handles all CSV expense data operations
    
    def __init__(self, csv_path: str):
        self.csv_path = csv_path
        self.df = None
        self.load_data()
    
    def load_data(self):
        # Load expenses from CSV
        try:
            self.df = pd.read_csv(self.csv_path)
            self.df['date'] = pd.to_datetime(self.df['date'])
            self.df['amount'] = self.df['amount'].astype(float)
            print(f"✓ Loaded {len(self.df)} expenses")
        except Exception as e:
            print(f"✗ Error loading CSV: {e}")
            self.df = pd.DataFrame()
    
    def get_expenses(self, start_date: Optional[str] = None, 
                     end_date: Optional[str] = None) -> List[Dict]:
        # Get all expenses or filter by date range
        df_filtered = self.df.copy()
        
        if start_date:
            df_filtered = df_filtered[df_filtered['date'] >= pd.to_datetime(start_date)]
        if end_date:
            df_filtered = df_filtered[df_filtered['date'] <= pd.to_datetime(end_date)]
        
        return df_filtered.to_dict('records')
    
    def filter_by_category(self, category: str) -> List[Dict]:
        # Filter expenses by category
        filtered = self.df[self.df['category'].str.lower() == category.lower()]
        return filtered.to_dict('records')
    
    def calculate_totals(self, category: Optional[str] = None,
                        start_date: Optional[str] = None,
                        end_date: Optional[str] = None) -> Dict:
        # Calculate spending totals
        expenses = self.get_expenses(start_date, end_date)
        df_temp = pd.DataFrame(expenses)
        
        if category:
            df_temp = df_temp[df_temp['category'].str.lower() == category.lower()]
        
        if df_temp.empty:
            return {"total": 0, "count": 0, "average": 0}
        
        return {
            "total": float(df_temp['amount'].sum()),
            "count": len(df_temp),
            "average": float(df_temp['amount'].mean()),
            "by_category": df_temp.groupby('category')['amount'].sum().to_dict()
        }
    
    def find_duplicates(self, threshold_hours: int = 24) -> List[Dict]:
        # Find potential duplicate transactions
        duplicates = []
        df_sorted = self.df.sort_values('date')
        
        for i in range(len(df_sorted) - 1):
            current = df_sorted.iloc[i]
            next_row = df_sorted.iloc[i + 1]
            
            # Check if same merchant and similar amount within time threshold
            time_diff = (next_row['date'] - current['date']).total_seconds() / 3600
            amount_diff = abs(current['amount'] - next_row['amount'])
            
            if (current['merchant'] == next_row['merchant'] and 
                amount_diff < 1.0 and 
                time_diff <= threshold_hours):
                duplicates.append({
                    "transaction_1": current.to_dict(),
                    "transaction_2": next_row.to_dict(),
                    "confidence": "high"
                })
        
        return duplicates
    
    def get_spending_patterns(self) -> Dict:
        # Analyze spending patterns
        return {
            "top_merchants": self.df.groupby('merchant')['amount'].sum().nlargest(5).to_dict(),
            "category_breakdown": self.df.groupby('category')['amount'].sum().to_dict(),
            "payment_method_usage": self.df['payment_method'].value_counts().to_dict(),
            "average_transaction": float(self.df['amount'].mean()),
            "total_spending": float(self.df['amount'].sum())
        }