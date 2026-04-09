import copy
from typing import List, Dict, Any
import re

def rank_intent_quotes(intent_quotes: List[Dict[str, Any]], 
                      ranking_strategy: str = "intent_count",
                      intent_weights: Dict[str, float] = None) -> List[Dict[str, Any]]:
    """
    Rank intent_aware_traces[query]["quotes"]["intent_quotes"] based on the quote["intent"]
    
    Args:
        intent_quotes: List of quote dictionaries with 'intent' field
        ranking_strategy: One of ["intent_count", "intent_quality", "intent_relevance", "custom_weights"]
        intent_weights: Dictionary mapping intent types to weights (for custom_weights strategy)
    
    Returns:
        Ranked list of quotes
    """
    
    def extract_intent_type(intent_str: str) -> str:
        """Extract the intent type from intent string like '[USES]: ...' -> 'USES'"""
        match = re.match(r'\[([^\]]+)\]:', intent_str)
        return match.group(1) if match else "UNKNOWN"
    
    def calculate_intent_score(quote: Dict[str, Any]) -> float:
        """Calculate score for a quote based on its intents"""
        intents = quote.get("intent", [])
        
        if not intents:
            return 0.0
        
        if ranking_strategy == "intent_count":
            # Simple count of intents
            return len(intents)
        
        elif ranking_strategy == "intent_quality":
            # Score based on quality of intent types
            quality_scores = {
                "USES": 3.0,
                "COMPARISON": 2.5,
                "CONTRAST": 2.5,
                "COMPARISON OR CONTRAST": 2.5,
                "METHOD": 3.0,
                "RESULT": 2.0,
                "BACKGROUND": 1.5,
                "LIMITATION": 2.0,
                "FUTURE": 1.5,
                "UNKNOWN": 1.0
            }
            
            total_score = 0
            for intent in intents:
                intent_type = extract_intent_type(intent)
                total_score += quality_scores.get(intent_type, 1.0)
            
            return total_score
        
        elif ranking_strategy == "intent_relevance":
            # Score based on relevance (longer, more detailed intents get higher scores)
            total_score = 0
            for intent in intents:
                # Remove the intent type prefix and count meaningful words
                intent_content = re.sub(r'^\[[^\]]+\]:\s*', '', intent)
                word_count = len(intent_content.split())
                total_score += min(word_count / 10.0, 2.0)  # Cap at 2.0 per intent
            
            return total_score
        
        elif ranking_strategy == "custom_weights":
            # Use custom weights provided by user
            if not intent_weights:
                return len(intents)  # Fallback to count
            
            total_score = 0
            for intent in intents:
                intent_type = extract_intent_type(intent)
                total_score += intent_weights.get(intent_type, 1.0)
            
            return total_score
        
        else:
            return len(intents)  # Default fallback
    
    # Create a copy to avoid modifying original data
    ranked_quotes = copy.deepcopy(intent_quotes)
    
    # Calculate scores and add them to quotes
    for quote in ranked_quotes:
        quote["intent_score"] = calculate_intent_score(quote)
    
    # Sort by score in descending order
    ranked_quotes.sort(key=lambda x: x["intent_score"], reverse=True)
    
    return ranked_quotes

def analyze_intent_distribution(intent_quotes: List[Dict[str, Any]]) -> Dict[str, int]:
    """Analyze the distribution of intent types in the quotes"""
    intent_counts = {}
    
    for quote in intent_quotes:
        intents = quote.get("intent", [])
        for intent in intents:
            # Extract intent type
            match = re.match(r'\[([^\]]+)\]:', intent)
            if match:
                intent_type = match.group(1)
                intent_counts[intent_type] = intent_counts.get(intent_type, 0) + 1
    
    return dict(sorted(intent_counts.items(), key=lambda x: x[1], reverse=True))

def get_top_intent_quotes(intent_quotes: List[Dict[str, Any]], 
                         top_k: int = 10,
                         ranking_strategy: str = "intent_count") -> List[Dict[str, Any]]:
    """Get top-k quotes based on intent ranking"""
    ranked_quotes = rank_intent_quotes(intent_quotes, ranking_strategy)
    return ranked_quotes[:top_k]

# Example usage functions
def rank_quotes_for_query(intent_aware_traces: Dict[str, Any], 
                         query: str,
                         ranking_strategy: str = "intent_count") -> List[Dict[str, Any]]:
    """Rank intent quotes for a specific query"""
    if query not in intent_aware_traces:
        return []
    
    intent_quotes = intent_aware_traces[query]["quotes"]["intent_quotes"]
    return rank_intent_quotes(intent_quotes, ranking_strategy)

def print_ranking_summary(ranked_quotes: List[Dict[str, Any]], query: str = ""):
    """Print a summary of the ranking results"""
    print(f"\n=== Ranking Summary for: {query} ===")
    print(f"Total quotes ranked: {len(ranked_quotes)}")
    
    if not ranked_quotes:
        print("No quotes to rank")
        return
    
    print(f"\nTop 5 quotes:")
    for i, quote in enumerate(ranked_quotes[:5]):
        score = quote.get("intent_score", 0)
        intents = quote.get("intent", [])
        print(f"{i+1}. Score: {score:.2f} | Key: {quote['key']}")
        print(f"   Intents: {len(intents)}")
        for intent in intents[:2]:  # Show first 2 intents
            print(f"   - {intent}")
        if len(intents) > 2:
            print(f"   ... and {len(intents) - 2} more")
        print()

# Example custom weights for different intent types
CUSTOM_INTENT_WEIGHTS = {
    "USES": 4.0,           # High weight for usage information
    "METHOD": 3.5,         # High weight for methodological information
    "COMPARISON": 3.0,     # Medium-high for comparisons
    "CONTRAST": 3.0,       # Medium-high for contrasts
    "RESULT": 2.5,         # Medium for results
    "LIMITATION": 2.0,     # Medium for limitations
    "BACKGROUND": 1.5,     # Lower for background
    "FUTURE": 1.0,         # Lower for future work
} 