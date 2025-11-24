import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)

try:
    from ..tools.production_tools import TBSProductionTools
    from ..services.tbs_analyzer import TBSAnalyzer
except ImportError:
    from tools.production_tools import TBSProductionTools
    from services.tbs_analyzer import TBSAnalyzer

class TBSProductionAgent:
    """
    TBS Production Agent for conversational TBS analysis and monitoring.

    This agent provides proactive insights and responds to natural language
    queries about TBS (Tandan Buah Segar) production data.
    """

    def __init__(self):
        self.tools = TBSProductionTools()
        self.analyzer = TBSAnalyzer()
        self.conversation_history: List[Dict] = []

        # Indonesian to English query mapping
        self.indonesian_mappings = {
            "tampilkan": "show",
            "TBS": "TBS",
            "tbs": "TBS",
            "kemarin": "yesterday",
            "hari ini": "today",
            "hari ini": "today",
            "minggu ini": "this week",
            "bulan ini": "this month",
            "trend": "trend",
            "perbandingan": "comparison",
            "sumber": "source",
            "sendiri": "own",
            "pihak ketiga": "third party",
            "efisiensi": "efficiency",
            "anomali": "anomaly",
            "peringatan": "alert",
            "turun": "drop",
            "naik": "increase",
            "kemarin": "yesterday",
            "produksi": "production"
        }

    def get_daily_tbs(self, date: Optional[str] = None) -> Dict:
        """
        Get daily TBS production data

        Args:
            date: Date in YYYY-MM-DD format (defaults to latest available)

        Returns:
            Dictionary with daily TBS data
        """
        try:
            if date:
                result = self.tools.get_tbs_for_date(date)
            else:
                # Get the latest available data
                result = self.analyzer.get_daily_tbs()
                if "error" in result:
                    # Try today if latest failed
                    result = self.tools.get_today_tbs()
                    if "error" in result:
                        # Try yesterday
                        result = self.tools.get_yesterday_tbs()

            return result
        except Exception as e:
            logger.error(f"Error in get_daily_tbs: {e}")
            return {"error": str(e)}

    def process_query(self, query: str) -> Dict:
        """
        Process a natural language query about TBS production

        Args:
            query: Natural language query (English or Indonesian)

        Returns:
            Dictionary with response and data
        """
        try:
            # Log the query
            logger.info(f"Processing query: {query}")

            # Normalize and detect language
            normalized_query = self._normalize_query(query)
            is_indonesian = self._is_indonesian_query(query)

            # Parse the query to determine intent
            intent, parameters = self._parse_query(normalized_query)

            # Process based on intent
            response = self._handle_intent(intent, parameters, is_indonesian)

            # Add context from conversation history
            response["query"] = query
            response["language"] = "Indonesian" if is_indonesian else "English"
            response["intent"] = intent

            # Store in conversation history
            self.conversation_history.append({
                "query": query,
                "intent": intent,
                "timestamp": datetime.now().isoformat()
            })

            # Keep only last 10 queries
            if len(self.conversation_history) > 10:
                self.conversation_history = self.conversation_history[-10:]

            return response

        except Exception as e:
            logger.error(f"Error processing query: {e}")
            return {
                "error": str(e),
                "query": query,
                "response": "Maaf, terjadi kesalahan saat memproses pertanyaan Anda." if self._is_indonesian_query(query) else "Sorry, there was an error processing your query."
            }

    def _normalize_query(self, query: str) -> str:
        """Normalize query by removing extra spaces and converting to lowercase"""
        return re.sub(r'\s+', ' ', query.lower().strip())

    def _is_indonesian_query(self, query: str) -> bool:
        """Detect if query is in Indonesian"""
        indonesian_keywords = [
            "tampilkan", "kemarin", "hari ini", "minggu ini", "bulan ini",
            "perbandingan", "sumber", "sendiri", "pihak ketiga", "efisiensi",
            "anomali", "peringatan", "turun", "naik", "produksi", "TBS", "tbs"
        ]
        return any(keyword in query.lower() for keyword in indonesian_keywords)

    def _parse_query(self, query: str) -> Tuple[str, Dict]:
        """
        Parse query to determine intent and extract parameters

        Args:
            query: Normalized query string

        Returns:
            Tuple of (intent, parameters)
        """
        # Daily queries
        if any(word in query for word in ["today", "kemarin", "hari ini", "yesterday"]):
            if "yesterday" in query or "kemarin" in query:
                return "daily_tbs", {"date": "yesterday"}
            else:
                return "daily_tbs", {"date": "today"}

        # Trend analysis
        if any(word in query for word in ["trend", "tren", "selama", "during", "over"]):
            # Extract number of days
            days_match = re.search(r'(\d+)\s*(day|hari|days|minggu|week|weeks)', query)
            if days_match:
                days = int(days_match.group(1))
                if "minggu" in query or "week" in query:
                    days *= 7
            else:
                days = 30  # Default to 30 days

            return "trend_analysis", {"days": days}

        # Source comparison
        if any(word in query for word in ["compare", "comparison", "perbandingan", "vs", "versus", "against"]):
            if "source" in query or "sumber" in query:
                return "source_comparison", {}
            return "trend_analysis", {}  # Default for comparison queries

        # Efficiency queries
        if any(word in query for word in ["efficiency", "efisiensi", "yield", "hasil"]):
            return "efficiency_analysis", {}

        # Anomaly/Alert queries
        if any(word in query for word in ["anomaly", "anomali", "alert", "peringatan", "drop", "turun", "increase", "naik"]):
            return "anomaly_detection", {}

        # Weekly/Monthly summary
        if any(word in query for word in ["week", "minggu", "month", "bulan", "summary", "ringkasan"]):
            if "week" in query or "minggu" in query:
                return "weekly_summary", {}
            else:
                return "monthly_summary", {}

        # Default to daily TBS
        return "daily_tbs", {}

    def _handle_intent(self, intent: str, parameters: Dict, is_indonesian: bool) -> Dict:
        """
        Handle different query intents

        Args:
            intent: Parsed intent
            parameters: Extracted parameters
            is_indonesian: Whether query is in Indonesian

        Returns:
            Response dictionary
        """
        if intent == "daily_tbs":
            return self._handle_daily_tbs(parameters, is_indonesian)
        elif intent == "trend_analysis":
            return self._handle_trend_analysis(parameters, is_indonesian)
        elif intent == "source_comparison":
            return self._handle_source_comparison(parameters, is_indonesian)
        elif intent == "efficiency_analysis":
            return self._handle_efficiency_analysis(parameters, is_indonesian)
        elif intent == "anomaly_detection":
            return self._handle_anomaly_detection(parameters, is_indonesian)
        elif intent == "weekly_summary":
            return self._handle_weekly_summary(parameters, is_indonesian)
        elif intent == "monthly_summary":
            return self._handle_monthly_summary(parameters, is_indonesian)
        else:
            return self._default_response(is_indonesian)

    def _handle_daily_tbs(self, parameters: Dict, is_indonesian: bool) -> Dict:
        """Handle daily TBS query"""
        date_param = parameters.get("date")

        if date_param == "yesterday":
            data = self.tools.get_yesterday_tbs()
        elif date_param == "today":
            data = self.tools.get_today_tbs()
        else:
            data = self.get_daily_tbs()

        if "error" in data:
            return {
                "response": "Maaf, data TBS tidak tersedia." if is_indonesian else "Sorry, TBS data is not available.",
                "data": data
            }

        # Format response
        if is_indonesian:
            response = f"Data TBS tanggal {data['date'][:10]}:\n"
            response += f"• Total TBS: {data['total_tbs']:,.0f} kg\n"
            response += f"• TBS dari kebun sendiri: {data['own_plantations']:,.0f} kg\n"
            response += f"• TBS dari pihak ketiga: {data['third_party']:,.0f} kg\n"
            response += f"• Efisiensi TBS: {data['efficiency']['tbs_efficiency']*100:.2f}%"
        else:
            response = f"TBS data for {data['date'][:10]}:\n"
            response += f"• Total TBS: {data['total_tbs']:,.0f} kg\n"
            response += f"• Own plantations: {data['own_plantations']:,.0f} kg\n"
            response += f"• Third-party: {data['third_party']:,.0f} kg\n"
            response += f"• TBS efficiency: {data['efficiency']['tbs_efficiency']*100:.2f}%"

        return {
            "response": response,
            "data": data
        }

    def _handle_trend_analysis(self, parameters: Dict, is_indonesian: bool) -> Dict:
        """Handle trend analysis query"""
        days = parameters.get("days", 30)
        data = self.tools.get_tbs_trend(days=days)

        if "error" in data:
            return {
                "response": "Maaf, data tren tidak tersedia." if is_indonesian else "Sorry, trend data is not available.",
                "data": data
            }

        trend_direction = data["trend"]["direction"]
        change_percent = data["trend"]["latest_change_percent"]

        if is_indonesian:
            response = f"Analisis tren TBS selama {days} hari:\n"
            response += f"• Rata-rata TBS: {data['average_tbs']:,.0f} kg/hari\n"
            response += f"• Rata-rata efisiensi: {data['average_efficiency']*100:.2f}%\n"
            response += f"• Tren: {trend_direction} ({change_percent:+.2f}% dari hari sebelumnya)"
        else:
            response = f"TBS trend analysis for {days} days:\n"
            response += f"• Average TBS: {data['average_tbs']:,.0f} kg/day\n"
            response += f"• Average efficiency: {data['average_efficiency']*100:.2f}%\n"
            response += f"• Trend: {trend_direction} ({change_percent:+.2f}% from previous day)"

        return {
            "response": response,
            "data": data
        }

    def _handle_source_comparison(self, parameters: Dict, is_indonesian: bool) -> Dict:
        """Handle source comparison query"""
        # Get last 7 days for comparison
        end_date = datetime.now()
        start_date = end_date - timedelta(days=7)

        data = self.tools.compare_tbs_sources(
            start_date.strftime('%Y-%m-%d'),
            end_date.strftime('%Y-%m-%d')
        )

        if "error" in data:
            return {
                "response": "Maaf, data perbandingan tidak tersedia." if is_indonesian else "Sorry, comparison data is not available.",
                "data": data
            }

        if is_indonesian:
            response = f"Perbandingan sumber TBS (7 hari terakhir):\n"
            response += f"• Total TBS: {data['total_tbs']:,.0f} kg\n"
            response += f"• Kebun sendiri: {data['own_plantations']['amount']:,.0f} kg ({data['own_plantations']['percentage']:.1f}%)\n"
            response += f"• Pihak ketiga: {data['third_party']['amount']:,.0f} kg ({data['third_party']['percentage']:.1f}%)"
        else:
            response = f"TBS source comparison (last 7 days):\n"
            response += f"• Total TBS: {data['total_tbs']:,.0f} kg\n"
            response += f"• Own plantations: {data['own_plantations']['amount']:,.0f} kg ({data['own_plantations']['percentage']:.1f}%)\n"
            response += f"• Third-party: {data['third_party']['amount']:,.0f} kg ({data['third_party']['percentage']:.1f}%)"

        return {
            "response": response,
            "data": data
        }

    def _handle_efficiency_analysis(self, parameters: Dict, is_indonesian: bool) -> Dict:
        """Handle efficiency analysis query"""
        # Get month-to-date efficiency
        today = datetime.now()
        start_of_month = today.replace(day=1)

        data = self.tools.get_efficiency_metrics(
            start_of_month.strftime('%Y-%m-%d'),
            today.strftime('%Y-%m-%d')
        )

        if "error" in data:
            return {
                "response": "Maaf, data efisiensi tidak tersedia." if is_indonesian else "Sorry, efficiency data is not available.",
                "data": data
            }

        if is_indonesian:
            response = f"Analisis efisiensi (bulan ini):\n"
            response += f"• Total TBS: {data['total_tbs']:,.0f} kg\n"
            response += f"• Total FFB: {data['total_ffb']:,.0f} kg\n"
            response += f"• Efisiensi TBS: {data['efficiency']['tbs_efficiency']*100:.2f}%\n"
            response += f"• Yield CPO: {data['efficiency']['cpo_yield']*100:.2f}%\n"
            response += f"• Yield PK: {data['efficiency']['pk_yield']*100:.2f}%"
        else:
            response = f"Efficiency analysis (this month):\n"
            response += f"• Total TBS: {data['total_tbs']:,.0f} kg\n"
            response += f"• Total FFB: {data['total_ffb']:,.0f} kg\n"
            response += f"• TBS efficiency: {data['efficiency']['tbs_efficiency']*100:.2f}%\n"
            response += f"• CPO yield: {data['efficiency']['cpo_yield']*100:.2f}%\n"
            response += f"• PK yield: {data['efficiency']['pk_yield']*100:.2f}%"

        return {
            "response": response,
            "data": data
        }

    def _handle_anomaly_detection(self, parameters: Dict, is_indonesian: bool) -> Dict:
        """Handle anomaly detection query"""
        anomalies = self.tools.detect_tbs_anomalies(threshold=20.0)

        if not anomalies or "error" in anomalies:
            if is_indonesian:
                response = "Tidak ada anomali TBS yang terdeteksi dalam 60 hari terakhir."
            else:
                response = "No TBS anomalies detected in the last 60 days."
            return {
                "response": response,
                "data": {"anomalies": anomalies}
            }

        # Format anomalies
        if is_indonesian:
            response = f"Ditemukan {len(anomalies)} anomali TBS:\n\n"
            for anomaly in anomalies[:5]:  # Show top 5
                response += f"• {anomaly['date'][:10]}: "
                response += f"penurunan {abs(anomaly['change_percent']):.1f}% " if anomaly['type'] == 'drop' else f"peningkatan {anomaly['change_percent']:.1f}% "
                response += f"(dari {anomaly['previous_tbs']:,.0f} ke {anomaly['current_tbs']:,.0f} kg)\n"
        else:
            response = f"Found {len(anomalies)} TBS anomalies:\n\n"
            for anomaly in anomalies[:5]:  # Show top 5
                response += f"• {anomaly['date'][:10]}: "
                response += f"{abs(anomaly['change_percent']):.1f}% drop " if anomaly['type'] == 'drop' else f"{anomaly['change_percent']:.1f}% increase "
                response += f"(from {anomaly['previous_tbs']:,.0f} to {anomaly['current_tbs']:,.0f} kg)\n"

        return {
            "response": response,
            "data": {"anomalies": anomalies}
        }

    def _handle_weekly_summary(self, parameters: Dict, is_indonesian: bool) -> Dict:
        """Handle weekly summary query"""
        data = self.tools.get_week_tbs_summary()

        if "error" in data:
            return {
                "response": "Maaf, ringkasan minggu ini tidak tersedia." if is_indonesian else "Sorry, this week's summary is not available.",
                "data": data
            }

        if is_indonesian:
            response = f"Ringkasan produksi minggu ini:\n"
            response += f"• Total TBS: {data['total_tbs']:,.0f} kg\n"
            response += f"• Efisiensi: {data['efficiency']['tbs_efficiency']*100:.2f}%\n"
            response += f"• Hari produksi: {data['data_points']} hari"
        else:
            response = f"This week's production summary:\n"
            response += f"• Total TBS: {data['total_tbs']:,.0f} kg\n"
            response += f"• Efficiency: {data['efficiency']['tbs_efficiency']*100:.2f}%\n"
            response += f"• Production days: {data['data_points']} days"

        return {
            "response": response,
            "data": data
        }

    def _handle_monthly_summary(self, parameters: Dict, is_indonesian: bool) -> Dict:
        """Handle monthly summary query"""
        data = self.tools.get_month_tbs_summary()

        if "error" in data:
            return {
                "response": "Maaf, ringkasan bulan ini tidak tersedia." if is_indonesian else "Sorry, this month's summary is not available.",
                "data": data
            }

        if is_indonesian:
            response = f"Ringkasan produksi bulan ini:\n"
            response += f"• Total TBS: {data['total_tbs']:,.0f} kg\n"
            response += f"• Total FFB: {data['total_ffb']:,.0f} kg\n"
            response += f"• Efisiensi TBS: {data['efficiency']['tbs_efficiency']*100:.2f}%\n"
            response += f"• Hari produksi: {data['data_points']} hari"
        else:
            response = f"This month's production summary:\n"
            response += f"• Total TBS: {data['total_tbs']:,.0f} kg\n"
            response += f"• Total FFB: {data['total_ffb']:,.0f} kg\n"
            response += f"• TBS efficiency: {data['efficiency']['tbs_efficiency']*100:.2f}%\n"
            response += f"• Production days: {data['data_points']} days"

        return {
            "response": response,
            "data": data
        }

    def _default_response(self, is_indonesian: bool) -> Dict:
        """Default response for unrecognized queries"""
        if is_indonesian:
            response = "Saya dapat membantu Anda dengan informasi tentang:\n"
            response += "• Data TBS harian ('tampilkan TBS kemarin')\n"
            response += "• Analisis tren ('tampilkan tren TBS 30 hari')\n"
            response += "• Perbandingan sumber ('perbandingan TBS kebun vs pihak ketiga')\n"
            response += "• Anomali produksi ('cek anomali TBS')"
        else:
            response = "I can help you with:\n"
            response += "• Daily TBS data ('show today's TBS')\n"
            response += "• Trend analysis ('show TBS trend 30 days')\n"
            response += "• Source comparison ('compare TBS own vs third-party')\n"
            response += "• Production anomalies ('check TBS anomalies')"

        return {
            "response": response,
            "data": {}
        }

    def get_proactive_insights(self) -> List[Dict]:
        """
        Generate proactive insights based on recent data

        Returns:
            List of proactive insights
        """
        try:
            insights = []

            # Check for recent anomalies
            anomalies = self.tools.detect_tbs_anomalies(threshold=20.0)
            if anomalies:
                recent_anomaly = anomalies[0]
                insights.append({
                    "type": "anomaly",
                    "severity": recent_anomaly["severity"],
                    "message": f"TBS {recent_anomaly['type']} detected: {abs(recent_anomaly['change_percent']):.1f}% on {recent_anomaly['date'][:10]}",
                    "action": "Review production factors and supply chain"
                })

            # Check weekly efficiency
            week_data = self.tools.get_week_tbs_summary()
            if "efficiency" in week_data and week_data["efficiency"]["tbs_efficiency"] < 0.8:
                insights.append({
                    "type": "efficiency",
                    "severity": "warning",
                    "message": f"Weekly TBS efficiency below target: {week_data['efficiency']['tbs_efficiency']*100:.1f}%",
                    "action": "Investigate processing bottlenecks"
                })

            # Check for missing days
            yesterday = self.tools.get_yesterday_tbs()
            if "error" in yesterday or yesterday.get("total_tbs", 0) == 0:
                insights.append({
                    "type": "data_quality",
                    "severity": "warning",
                    "message": "No production data for yesterday",
                    "action": "Verify data collection and reporting"
                })

            return insights

        except Exception as e:
            logger.error(f"Error generating proactive insights: {e}")
            return []

    def close(self):
        """Close all connections"""
        if self.tools:
            self.tools.close()
