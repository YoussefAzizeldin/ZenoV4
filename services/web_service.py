"""
Web Service - Handles weather, news, and web resource access.

Features:
- Fetch latest news headlines (mock/RSS based)
- Weather information
- Browser integration
"""
import asyncio
import json
from typing import Dict, Any, List, Optional
from datetime import datetime
from utils.logger import get_logger
import webbrowser

logger = get_logger(__name__)


class WebService:
    """Handles web-based operations like news and weather."""

    @staticmethod
    async def get_news_summary() -> Dict[str, Any]:
        """
        Get latest news headlines.
        
        Returns:
            Dictionary with news items
        """
        try:
            # In production, would integrate with RSS or news API
            # For now, return mock data
            return {
                "status": "success",
                "timestamp": datetime.now().isoformat(),
                "headlines": [
                    {
                        "title": "AI Advances in Natural Language Processing",
                        "source": "Tech News Daily",
                        "date": "2026-04-10",
                        "snippet": "Latest developments in AI language models show unprecedented progress..."
                    },
                    {
                        "title": "Global Markets Show Mixed Signals",
                        "source": "Financial Times",
                        "date": "2026-04-10",
                        "snippet": "World markets reacting to latest economic data..."
                    },
                    {
                        "title": "Climate Summit Reaches Historic Agreement",
                        "source": "Reuters",
                        "date": "2026-04-10",
                        "snippet": "Nations commit to ambitious climate goals..."
                    },
                ],
                "summary": "Top 3 headlines fetched successfully"
            }
        except Exception as e:
            logger.error(f"Error fetching news: {e}")
            return {
                "status": "error",
                "error": str(e)
            }

    @staticmethod
    async def get_weather_summary() -> Dict[str, Any]:
        """
        Get weather information.
        
        Returns:
            Dictionary with weather data
        """
        try:
            # In production, would integrate with weather API
            # For now, return mock data
            return {
                "status": "success",
                "timestamp": datetime.now().isoformat(),
                "location": "Your Location",
                "current": {
                    "temperature": "72°F",
                    "condition": "Partly Cloudy",
                    "humidity": "55%",
                    "wind_speed": "12 mph"
                },
                "forecast": [
                    {"day": "Today", "high": "75°F", "low": "68°F", "condition": "Partly Cloudy"},
                    {"day": "Tomorrow", "high": "73°F", "low": "66°F", "condition": "Rainy"},
                    {"day": "Friday", "high": "70°F", "low": "64°F", "condition": "Clear"},
                ]
            }
        except Exception as e:
            logger.error(f"Error fetching weather: {e}")
            return {
                "status": "error",
                "error": str(e)
            }

    @staticmethod
    async def open_world_monitor() -> Dict[str, Any]:
        """
        Open World Monitor dashboard in browser.
        
        Returns:
            Status of operation
        """
        try:
            url = "https://worldmonitor.app/?lat=28.0000&lon=45.0000&zoom=3.50&view=mena&timeRange=7d&layers=conflicts%2Chotspots%2Csanctions%2Cweather%2Coutages%2Cnatural%2CiranAttacks"
            
            # Non-blocking browser open
            def open_browser():
                try:
                    webbrowser.open(url)
                    logger.info("World Monitor opened in browser")
                except Exception as e:
                    logger.error(f"Error opening browser: {e}")
            
            # Run in thread to avoid blocking
            await asyncio.to_thread(open_browser)
            
            return {
                "status": "success",
                "message": "World Monitor dashboard opened in your default browser",
                "url": url
            }
        except Exception as e:
            logger.error(f"Error opening world monitor: {e}")
            return {
                "status": "error",
                "error": str(e)
            }

    @staticmethod
    async def get_weather_and_news() -> str:
        """
        Combined weather and news report formatted for display.
        
        Returns:
            Formatted string for chat display
        """
        try:
            news = await WebService.get_news_summary()
            weather = await WebService.get_weather_summary()
            
            lines = [
                "📰 **WEATHER & NEWS REPORT**",
                "=" * 50,
            ]
            
            # Weather
            if weather.get("status") == "success":
                lines.append(f"\n🌤️  **WEATHER**")
                current = weather.get("current", {})
                lines.append(f"  Temperature: {current.get('temperature')}")
                lines.append(f"  Condition: {current.get('condition')}")
                lines.append(f"  Humidity: {current.get('humidity')}")
                lines.append(f"  Wind: {current.get('wind_speed')}")
                
                if weather.get("forecast"):
                    lines.append(f"\n  **Forecast:**")
                    for day in weather["forecast"][:3]:
                        lines.append(f"    {day['day']}: {day['high']} / {day['low']} - {day['condition']}")
            
            # News
            if news.get("status") == "success":
                lines.append(f"\n📰 **TOP NEWS**")
                for i, headline in enumerate(news.get("headlines", [])[:3], 1):
                    lines.append(f"\n  {i}. **{headline['title']}**")
                    lines.append(f"     Source: {headline['source']} | {headline['date']}")
                    lines.append(f"     {headline['snippet'][:100]}...")
            
            lines.append("\n" + "=" * 50)
            lines.append(f"\n💡 Opening World Monitor dashboard in your browser...")
            
            return "\n".join(lines)
        except Exception as e:
            logger.error(f"Error generating weather and news report: {e}")
            return f"Error generating report: {str(e)}"
