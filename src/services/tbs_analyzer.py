from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, desc, func
import pandas as pd
import logging

try:
    from ..database import SessionLocal
    from ..domain_models.tbs_production import TBSProduction
except ImportError:
    from database import SessionLocal
    from domain_models.tbs_production import TBSProduction

logger = logging.getLogger(__name__)

class TBSAnalyzer:
    """
    Service for analyzing TBS (Tandan Buah Segar) production data
    and providing business intelligence insights.
    """
    def __init__(self, db: Optional[Session] = None):
        self.db = db or SessionLocal()

    def calculate_tbs_efficiency(self, tbs_receive: float, ffb_process: float) -> float:
        """
        Calculate TBS efficiency: FFB_Process / TBS_Receive ratio

        Args:
            tbs_receive: Total TBS received (in kg)
            ffb_process: Fresh Fruit Bunches processed (in kg)

        Returns:
            Efficiency ratio as decimal (e.g., 0.85 for 85%)
        """
        if tbs_receive <= 0:
            return 0.0
        return round(ffb_process / tbs_receive, 4)

    def get_daily_tbs(self, target_date: Optional[datetime] = None) -> Dict:
        """
        Get TBS data for a specific date

        Args:
            target_date: Date to analyze (defaults to latest date in database)

        Returns:
            Dictionary with daily TBS breakdown
        """
        try:
            if target_date is None:
                # Get the latest date in the database
                latest_date = self.db.query(func.max(TBSProduction.production_date)).scalar()
                if not latest_date:
                    return {"error": "No data available"}
                target_date = latest_date

            # Query data for the target date
            record = self.db.query(TBSProduction).filter(
                TBSProduction.production_date == target_date
            ).first()

            if not record:
                return {"error": f"No data for date {target_date.date()}"}

            return {
                "date": record.production_date.isoformat(),
                "company_code": record.company_code,
                "company_name": record.company_name,
                "total_tbs": record.tbs_receive,
                "own_plantations": record.tbs_home_ground,
                "third_party": record.tbs_third_party,
                "ffb_process": record.ffb_process,
                "cpo_produce": record.cpo_produce,
                "pk_produce": record.pk_produce,
                "efficiency": {
                    "tbs_efficiency": record.tbs_efficiency,
                    "cpo_yield": record.cpo_yield,
                    "pk_yield": record.pk_yield
                }
            }

        except Exception as e:
            logger.error(f"Error getting daily TBS: {e}")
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
            # Get start date
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)

            # Query data for the period
            records = self.db.query(TBSProduction).filter(
                TBSProduction.production_date >= start_date,
                TBSProduction.production_date <= end_date
            ).order_by(TBSProduction.production_date).all()

            if not records:
                return {"error": f"No data available for the last {days} days"}

            # Convert to DataFrame for analysis
            df = pd.DataFrame([{
                "date": r.production_date,
                "total_tbs": r.tbs_receive,
                "own": r.tbs_home_ground,
                "third_party": r.tbs_third_party,
                "efficiency": r.tbs_efficiency
            } for r in records])

            # Calculate trend metrics
            avg_tbs = df['total_tbs'].mean()
            avg_efficiency = df['efficiency'].mean()

            # Calculate day-over-day change
            df['tbs_change'] = df['total_tbs'].pct_change() * 100

            return {
                "period": f"{days} days",
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "data_points": len(records),
                "average_tbs": round(avg_tbs, 2),
                "average_efficiency": round(avg_efficiency, 4),
                "trend": {
                    "direction": "increasing" if df['tbs_change'].iloc[-1] > 0 else "decreasing" if df['tbs_change'].iloc[-1] < 0 else "stable",
                    "latest_change_percent": round(df['tbs_change'].iloc[-1], 2) if not pd.isna(df['tbs_change'].iloc[-1]) else 0
                },
                "data": df.to_dict('records')
            }

        except Exception as e:
            logger.error(f"Error getting TBS trend: {e}")
            return {"error": str(e)}

    def compare_sources(self, start_date: datetime, end_date: datetime) -> Dict:
        """
        Compare TBS from own plantations vs third-party suppliers

        Args:
            start_date: Start date for comparison
            end_date: End date for comparison

        Returns:
            Dictionary with comparison data
        """
        try:
            # Query data for the period
            records = self.db.query(TBSProduction).filter(
                TBSProduction.production_date >= start_date,
                TBSProduction.production_date <= end_date
            ).order_by(TBSProduction.production_date).all()

            if not records:
                return {"error": f"No data available between {start_date.date()} and {end_date.date()}"}

            # Aggregate data
            total_own = sum(r.tbs_home_ground for r in records)
            total_third_party = sum(r.tbs_third_party for r in records)
            total_tbs = sum(r.tbs_receive for r in records)

            # Calculate percentages
            own_percentage = (total_own / total_tbs * 100) if total_tbs > 0 else 0
            third_party_percentage = (total_third_party / total_tbs * 100) if total_tbs > 0 else 0

            return {
                "period": {
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat()
                },
                "total_tbs": total_tbs,
                "own_plantations": {
                    "amount": total_own,
                    "percentage": round(own_percentage, 2)
                },
                "third_party": {
                    "amount": total_third_party,
                    "percentage": round(third_party_percentage, 2)
                },
                "data_points": len(records)
            }

        except Exception as e:
            logger.error(f"Error comparing sources: {e}")
            return {"error": str(e)}

    def detect_anomalies(self, threshold_percent: float = 20.0) -> List[Dict]:
        """
        Detect anomalies in TBS production (significant drops or increases)

        Args:
            threshold_percent: Percentage change threshold for anomaly detection (default: 20%)

        Returns:
            List of detected anomalies
        """
        try:
            # Get recent data (last 60 days for context)
            end_date = datetime.now()
            start_date = end_date - timedelta(days=60)

            records = self.db.query(TBSProduction).filter(
                TBSProduction.production_date >= start_date,
                TBSProduction.production_date <= end_date
            ).order_by(TBSProduction.production_date).all()

            if len(records) < 2:
                return []

            anomalies = []

            # Check each day against the previous day
            for i in range(1, len(records)):
                current = records[i]
                previous = records[i - 1]

                if previous.tbs_receive <= 0:
                    continue

                # Calculate percentage change
                change_percent = ((current.tbs_receive - previous.tbs_receive) / previous.tbs_receive) * 100

                # Check if it's an anomaly
                if abs(change_percent) >= threshold_percent:
                    anomalies.append({
                        "date": current.production_date.isoformat(),
                        "previous_date": previous.production_date.isoformat(),
                        "current_tbs": current.tbs_receive,
                        "previous_tbs": previous.tbs_receive,
                        "change_percent": round(change_percent, 2),
                        "type": "drop" if change_percent < 0 else "increase",
                        "severity": "critical" if abs(change_percent) >= 50 else "warning"
                    })

            return anomalies

        except Exception as e:
            logger.error(f"Error detecting anomalies: {e}")
            return []

    def get_efficiency_by_period(self, start_date: datetime, end_date: datetime) -> Dict:
        """
        Get TBS efficiency metrics for a specific period

        Args:
            start_date: Start date
            end_date: End date

        Returns:
            Dictionary with efficiency metrics
        """
        try:
            # Query data for the period
            records = self.db.query(TBSProduction).filter(
                TBSProduction.production_date >= start_date,
                TBSProduction.production_date <= end_date
            ).all()

            if not records:
                return {"error": f"No data available between {start_date.date()} and {end_date.date()}"}

            # Calculate aggregated metrics
            total_tbs = sum(r.tbs_receive for r in records)
            total_ffb = sum(r.ffb_process for r in records)
            total_cpo = sum(r.cpo_produce for r in records)
            total_pk = sum(r.pk_produce for r in records)

            efficiency = self.calculate_tbs_efficiency(total_tbs, total_ffb)
            cpo_yield = (total_cpo / total_ffb) if total_ffb > 0 else 0
            pk_yield = (total_pk / total_ffb) if total_ffb > 0 else 0

            return {
                "period": {
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat()
                },
                "total_tbs": total_tbs,
                "total_ffb": total_ffb,
                "total_cpo": total_cpo,
                "total_pk": total_pk,
                "efficiency": {
                    "tbs_efficiency": round(efficiency, 4),
                    "cpo_yield": round(cpo_yield, 4),
                    "pk_yield": round(pk_yield, 4)
                },
                "data_points": len(records)
            }

        except Exception as e:
            logger.error(f"Error getting efficiency by period: {e}")
            return {"error": str(e)}

    def get_top_performing_days(self, limit: int = 10) -> List[Dict]:
        """
        Get top performing days by TBS efficiency

        Args:
            limit: Number of top days to return

        Returns:
            List of top performing days
        """
        try:
            # Query top performing days
            records = self.db.query(TBSProduction).order_by(
                desc(TBSProduction.tbs_efficiency)
            ).limit(limit).all()

            return [{
                "date": r.production_date.isoformat(),
                "company": r.company_name,
                "tbs_receive": r.tbs_receive,
                "ffb_process": r.ffb_process,
                "tbs_efficiency": r.tbs_efficiency
            } for r in records]

        except Exception as e:
            logger.error(f"Error getting top performing days: {e}")
            return []

    def close(self):
        """Close database connection"""
        if self.db:
            self.db.close()
