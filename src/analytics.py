import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, Any, List
import json

class AnalyticsEngine:
    def __init__(self):
        pass

    def process_data(self, data: str) -> pd.DataFrame:
        """Convert query result string to DataFrame"""
        try:
            # Assuming data is JSON or CSV-like string
            if data.startswith('['):
                # JSON array
                json_data = json.loads(data)
                return pd.DataFrame(json_data)
            else:
                # CSV-like string
                from io import StringIO
                return pd.read_csv(StringIO(data))
        except:
            # Fallback: treat as simple text
            return pd.DataFrame({"result": [data]})

    def generate_basic_stats(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Generate basic statistical analysis"""
        stats = {}
        for col in df.select_dtypes(include=['number']).columns:
            stats[col] = {
                "mean": df[col].mean(),
                "median": df[col].median(),
                "std": df[col].std(),
                "min": df[col].min(),
                "max": df[col].max()
            }
        return stats

    def create_visualization(self, df: pd.DataFrame, viz_type: str = "bar") -> str:
        """Create visualization and return HTML"""
        if df.empty:
            return "<p>No data available for visualization</p>"

        try:
            if viz_type == "bar":
                if len(df.columns) >= 2:
                    fig = px.bar(df, x=df.columns[0], y=df.columns[1])
                else:
                    fig = px.bar(df.iloc[:, 0])
            elif viz_type == "line":
                fig = px.line(df)
            elif viz_type == "scatter":
                if len(df.columns) >= 2:
                    fig = px.scatter(df, x=df.columns[0], y=df.columns[1])
                else:
                    fig = px.scatter(df)
            else:
                fig = px.bar(df)

            return fig.to_html(full_html=False)
        except Exception as e:
            return f"<p>Error creating visualization: {str(e)}</p>"

    def perform_analysis(self, query_result: str, analysis_type: str = "basic") -> Dict[str, Any]:
        """Perform comprehensive analysis on query results"""
        df = self.process_data(query_result)

        result = {
            "data_shape": df.shape,
            "columns": list(df.columns),
            "data_types": df.dtypes.to_dict()
        }

        if analysis_type == "basic":
            result["statistics"] = self.generate_basic_stats(df)
            result["visualization"] = self.create_visualization(df)
        elif analysis_type == "correlation":
            numeric_df = df.select_dtypes(include=['number'])
            if not numeric_df.empty:
                result["correlation"] = numeric_df.corr().to_dict()
                result["visualization"] = self.create_visualization(numeric_df, "scatter")

        return result