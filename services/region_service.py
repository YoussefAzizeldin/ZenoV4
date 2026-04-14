"""
Region Service - Provides location-based context for assistant responses.

Handles regional knowledge, cultural context, and location-aware responses.
"""
from typing import Dict, Any, Optional

from utils.logger import get_logger

logger = get_logger(__name__)


class RegionService:
    """Service for managing regional context and knowledge."""

    # UAE-specific knowledge base
    UAE_KNOWLEDGE = {
        "cities": [
            "Dubai", "Abu Dhabi", "Sharjah", "Ajman", "Fujairah",
            "Ras Al Khaimah", "Umm Al Quwain"
        ],
        "emirates": [
            "Dubai", "Abu Dhabi", "Sharjah", "Ajman", "Fujairah",
            "Ras Al Khaimah", "Umm Al Quwain"
        ],
        "timezone": "GST (Gulf Standard Time, UTC+4)",
        "currency": "AED (United Arab Emirates Dirham)",
        "official_language": "Arabic",
        "working_languages": ["Arabic", "English"],
        "weekend": "Friday-Saturday",
        "business_hours": "Sunday-Thursday, 8:00 AM - 6:00 PM",
        "public_services": {
            "police": "999",
            "ambulance": "999",
            "fire": "999",
            "traffic": "800-243",
            "electricity": "Contact local utility provider"
        },
        "cultural_notes": [
            "Greetings: 'As-salamu alaykum' (peace be upon you)",
            "Right hand is preferred for eating and giving",
            "Modest dress is respectful in public",
            "Ramadan fasting from dawn to sunset",
            "Friday is the holy day for prayer"
        ],
        "logistics": {
            "taxis": "Uber, Careem, Ekar",
            "delivery": "Talabat, Deliveroo, Zomato",
            "banking": "Most major banks have branches",
            "internet": "Fast and reliable across major cities"
        }
    }

    def __init__(self, default_region: str = "UAE"):
        """Initialize region service."""
        self.current_region = default_region
        self.knowledge_bases = {
            "UAE": self.UAE_KNOWLEDGE
        }
        logger.info(f"Region service initialized with default region: {default_region}")

    def set_region(self, region: str) -> None:
        """Set the current region."""
        if region in self.knowledge_bases:
            self.current_region = region
            logger.info(f"Region changed to: {region}")
        else:
            logger.warning(f"Unknown region: {region}, keeping current: {self.current_region}")

    def get_region_context(self, query: str = "") -> str:
        """
        Get contextual information for the current region.
        
        Args:
            query: Optional query to tailor the context
            
        Returns:
            str: Contextual information relevant to the region
        """
        if self.current_region not in self.knowledge_bases:
            return ""

        knowledge = self.knowledge_bases[self.current_region]
        context_parts = []

        # Add region identification
        context_parts.append(f"You are operating in the {self.current_region} region.")

        # Add relevant context based on query keywords
        query_lower = query.lower()

        if any(word in query_lower for word in ["time", "clock", "schedule"]):
            context_parts.append(f"Local timezone: {knowledge['timezone']}")
            context_parts.append(f"Business hours: {knowledge['business_hours']}")
            context_parts.append(f"Weekend: {knowledge['weekend']}")

        if any(word in query_lower for word in ["money", "pay", "cost", "price"]):
            context_parts.append(f"Local currency: {knowledge['currency']}")

        if any(word in query_lower for word in ["speak", "language", "talk"]):
            context_parts.append(f"Official language: {knowledge['official_language']}")
            context_parts.append(f"Common languages: {', '.join(knowledge['working_languages'])}")

        if any(word in query_lower for word in ["emergency", "help", "police", "ambulance"]):
            emergency_info = []
            for service, number in knowledge['public_services'].items():
                emergency_info.append(f"{service.title()}: {number}")
            context_parts.append("Emergency services: " + ", ".join(emergency_info))

        if any(word in query_lower for word in ["food", "delivery", "order", "eat"]):
            delivery_services = knowledge['logistics']['delivery']
            context_parts.append(f"Popular delivery services: {delivery_services}")

        if any(word in query_lower for word in ["transport", "taxi", "ride", "travel"]):
            taxi_services = knowledge['logistics']['taxis']
            context_parts.append(f"Taxi/ride services: {taxi_services}")

        # Add general cultural notes if query seems location-sensitive
        if any(word in query_lower for word in ["visit", "tourist", "culture", "custom", "respect"]):
            context_parts.append("Cultural notes: " + ", ".join(knowledge['cultural_notes']))

        # If no specific context, provide basic regional info
        if len(context_parts) == 1:
            cities = ", ".join(knowledge['cities'][:3])  # Top 3 cities
            context_parts.append(f"Major cities include: {cities}")
            context_parts.append(f"Currency: {knowledge['currency']}")

        return " ".join(context_parts)

    def get_location_info(self) -> Dict[str, Any]:
        """Get general information about the current region."""
        if self.current_region not in self.knowledge_bases:
            return {}

        knowledge = self.knowledge_bases[self.current_region]
        return {
            "region": self.current_region,
            "cities": knowledge["cities"],
            "timezone": knowledge["timezone"],
            "currency": knowledge["currency"],
            "languages": knowledge["working_languages"]
        }

    def is_location_sensitive(self, query: str) -> bool:
        """
        Determine if a query might benefit from location context.
        
        Args:
            query: User query
            
        Returns:
            bool: True if location context would be helpful
        """
        location_keywords = [
            "time", "timezone", "schedule", "business hours",
            "currency", "money", "pay", "cost",
            "language", "speak", "emergency", "police",
            "food", "delivery", "taxi", "transport",
            "visit", "tourist", "culture", "custom"
        ]
        
        query_lower = query.lower()
        return any(keyword in query_lower for keyword in location_keywords)