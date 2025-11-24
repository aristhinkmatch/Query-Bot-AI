from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging

try:
    from ..services.tbs_analyzer import TBSAnalyzer
    from ..data.palm_etl import ETLPipeline
except ImportError:
    from services.tbs_analyzer import TBSAnalyzer
    from data.palm_etl import ETLPipeline

logger = logging.getLogger(__name__)

class TBSProductionTools:
    """
    Collection of tools for TBS production monitoring and analysis.
    These tools are used by the TBS production agent to respond to user queries.
    """
    def __init__(self):
        self.analyzer = TBSAnalyzer()
        self.etl = ETLPipeline()

    def get_tbs_for_date(self, query_date: Optional[str] = None) -> Dict:
        """
        Get TBS production data for a specific date

        Args:
            query_date: Date in YYYY-MM-DD format (defaults to today)

        Returns:
            Dictionary with TBS data for the date
        """
        try:
            target_date = datetime.strptime(query_date, '%Y-%m-%d') if query_date else None
            result = self.analyzer.get_daily_tbs(target_date)
            return result
        except ValueError as e:
            return {"error": f"Invalid date format. Use YYYY-MM-DD: {e}"}
        except Exception as e:
            logger.error(f"Error in get_tbs_for_date: {e}")
            return {"error": str(e)}

    def get_tbs_trend(self, days: int = 30) -> Dict:
        """
        Get TBS trend over a period of days

        Args:
            days: Number of days to analyze (default: 30)

        Returns:
            Dictionary with trend data
        """
        try:
            result = self.analyzer.get_tbs_trend(days=days)
            return result
        except Exception as e:
            logger.error(f"Error in get_tbs_trend: {e}")
            return {"error": str(e)}

    def compare_tbs_sources(self, start_date: str, end_date: str) -> Dict:
        """
        Compare TBS from own plantations vs third-party suppliers

        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format

        Returns:
            Dictionary with comparison data
        """
        try:
            start = datetime.strptime(start_date, '%Y-%m-%d')
            end = datetime.strptime(end_date, '%Y-%m-%d')
            result = self.analyzer.compare_sources(start, end)
            return result
        except ValueError as e:
            return {"error": f"Invalid date format. Use YYYY-MM-DD: {e}"}
        except Exception as e:
            logger.error(f"Error in compare_tbs_sources: {e}")
            return {"error": str(e)}

    def detect_tbs_anomalies(self, threshold: float = 20.0) -> List[Dict]:
        """
        Detect anomalies in TBS production

        Args:
            threshold: Percentage change threshold for anomaly detection

        Returns:
            List of detected anomalies
        """
        try:
            anomalies = self.analyzer.detect_anomalies(threshold_percent=threshold)
            return anomalies
        except Exception as e:
            logger.error(f"Error in detect_tbs_anomalies: {e}")
            return [{"error": str(e)}]

    def get_efficiency_metrics(self, start_date: str, end_date: str) -> Dict:
        """
        Get TBS efficiency metrics for a specific period

        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format

        Returns:
            Dictionary with efficiency metrics
        """
        try:
            start = datetime.strptime(start_date, '%Y-%m-%d')
            end = datetime.strptime(end_date, '%Y-%m-%d')
            result = self.analyzer.get_efficiency_by_period(start, end)
            return result
        except ValueError as e:
            return {"error": f"Invalid date format. Use YYYY-MM-DD: {e}"}
        except Exception as e:
            logger.error(f"Error in get_efficiency_metrics: {e}")
            return {"error": str(e)}

    def refresh_data_from_csv(self) -> Dict:
        """
        Refresh data by reloading from final_df.csv

        Returns:
            Dictionary with refresh results
        """
        try:
            result = self.etl.run_full_pipeline()
            return {
                "status": "success",
                "message": "Data refreshed from CSV",
                "records_processed": result
            }
        except Exception as e:
            logger.error(f"Error refreshing data: {e}")
            return {"status": "error", "message": str(e)}

    def get_yesterday_tbs(self) -> Dict:
        """
        Get TBS data for yesterday

        Returns:
            Dictionary with yesterday's TBS data
        """
        try:
            yesterday = datetime.now() - timedelta(days=1)
            result = self.analyzer.get_daily_tbs(yesterday)
            return result
        except Exception as e:
            logger.error(f"Error getting yesterday's TBS: {e}")
            return {"error": str(e)}

    def get_today_tbs(self) -> Dict:
        """
        Get TBS data for today

        Returns:
            Dictionary with today's TBS data
        """
        try:
            today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            result = self.analyzer.get_daily_tbs(today)
            return result
        except Exception as e:
            logger.error(f"Error getting today's TBS: {e}")
            return {"error": str(e)}

    def get_week_tbs_summary(self) -> Dict:
        """
        Get TBS summary for the current week

        Returns:
            Dictionary with weekly summary
        """
        try:
            today = datetime.now()
            start_of_week = today - timedelta(days=today.weekday())
            result = self.analyzer.get_efficiency_by_period(start_of_week, today)
            return result
        except Exception as e:
            logger.error(f"Error getting week summary: {e}")
            return {"error": str(e)}

    def get_month_tbs_summary(self) -> Dict:
        """
        Get TBS summary for the current month

        Returns:
            Dictionary with monthly summary
        """
        try:
            today = datetime.now()
            start_of_month = today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            result = self.analyzer.get_efficiency_by_period(start_of_month, today)
            return result
        except Exception as e:
            logger.error(f"Error getting month summary: {e}")
            return {"error": str(e)}

    def get_top_performance_days(self, limit: int = 10) -> List[Dict]:
        """
        Get top performing days by TBS efficiency

        Args:
            limit: Number of days to return

        Returns:
            List of top performing days
        """
        try:
            days = self.analyzer.get_top_performing_days(limit=limit)
            return days
        except Exception as e:
            logger.error(f"Error getting top performance days: {e}")
            return [{"error": str(e)}]

    def calculate_efficiency(self, tbs_receive: float, ffb_process: float) -> Dict:
        """
        Calculate TBS efficiency on demand

        Args:
            tbs_receive: Total TBS received
            ffb_process: FFB processed

        Returns:
            Dictionary with efficiency calculation
        """
        try:
            efficiency = self.analyzer.calculate_tbs_efficiency(tbs_receive, ffb_process)
            return {
                "tbs_receive": tbs_receive,
                "ffb_process": ffb_process,
                "tbs_efficiency": efficiency,
                "efficiency_percentage": round(efficiency * 100, 2)
            }
        except Exception as e:
            logger.error(f"Error calculating efficiency: {e}")
            return {"error": str(e)}

    def get_alert_summary(self) -> Dict:
        """
        Get summary of all active alerts (anomalies, low efficiency, etc.)

        Returns:
            Dictionary with alert summary
        """
        try:
            # Get recent anomalies
            anomalies = self.analyzer.detect_anomalies(threshold_percent=20.0)

            # Get last 7 days data for efficiency check
            end_date = datetime.now()
            start_date = end_date - timedelta(days=7)

            efficiency_data = self.analyzer.get_efficiency_by_period(start_date, end_date)

            # Get yesterday's data for comparison
            yesterday = end_date - timedelta(days=1)
            yesterday_data = self.analyzer.get_daily_tbs(yesterday)

            alerts = {
                "timestamp": datetime.now().isoformat(),
                "anomalies": {
                    "count": len(anomalies),
                    "recent": anomalies[:5]  # Last 5 anomalies
                },
                "efficiency_alerts": [],
                "summary": {
                    "total_alerts": len(anomalies),
                    "status": "ok" if len(anomalies) == 0 else "warning"
                }
            }

            # Check for low efficiency
            if "efficiency" in efficiency_data and efficiency_data["efficiency"]["tbs_efficiency"] < 0.8:
                alerts["efficiency_alerts"].append({
                    "type": "low_efficiency",
                    "message": "TBS efficiency below 80%",
                    "value": efficiency_data["efficiency"]["tbs_efficiency"]
                })
                alerts["summary"]["total_alerts"] += 1
                alerts["summary"]["status"] = "warning"

            return alerts

        except Exception as e:
            logger.error(f"Error getting alert summary: {e}")
            return {"error": str(e)}

    def close(self):
        """Close all connections"""
        if self.analyzer:
            self.analyzer.close()
        if self.etl:
            self.etl.close()
