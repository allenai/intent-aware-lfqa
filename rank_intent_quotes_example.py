# Example usage for ranking intent quotes
from rank_intent_quotes import (
    rank_intent_quotes, 
    analyze_intent_distribution, 
    get_top_intent_quotes,
    print_ranking_summary,
    CUSTOM_INTENT_WEIGHTS
)

# Assuming you have intent_aware_traces and queries from your notebook
# This is how you would rank the quotes for each query:

def rank_all_queries(intent_aware_traces, queries, ranking_strategy="intent_quality"):
    """Rank intent quotes for all queries"""
    results = {}
    
    for query in queries:
        if query in intent_aware_traces:
            intent_quotes = intent_aware_traces[query]["quotes"]["intent_quotes"]
            
            # Filter out quotes with no intents
            quotes_with_intents = [q for q in intent_quotes if len(q.get("intent", [])) > 0]
            
            if quotes_with_intents:
                ranked_quotes = rank_intent_quotes(quotes_with_intents, ranking_strategy)
                results[query] = ranked_quotes
                
                # Print summary for this query
                print_ranking_summary(ranked_quotes, query)
    
    return results

# Example usage in your notebook:
"""
# Cell to add to your notebook:

from rank_intent_quotes import rank_intent_quotes, print_ranking_summary

# Rank quotes for a specific query
query = queries[0]  # or any specific query
intent_quotes = intent_aware_traces[query]["quotes"]["intent_quotes"]

# Filter quotes that have intents
quotes_with_intents = [q for q in intent_quotes if len(q.get("intent", [])) > 0]

# Rank using different strategies
ranked_by_count = rank_intent_quotes(quotes_with_intents, "intent_count")
ranked_by_quality = rank_intent_quotes(quotes_with_intents, "intent_quality")
ranked_by_relevance = rank_intent_quotes(quotes_with_intents, "intent_relevance")
ranked_by_custom = rank_intent_quotes(quotes_with_intents, "custom_weights", CUSTOM_INTENT_WEIGHTS)

# Print results
print("=== Ranking by Intent Count ===")
print_ranking_summary(ranked_by_count, query)

print("=== Ranking by Intent Quality ===")
print_ranking_summary(ranked_by_quality, query)

print("=== Ranking by Intent Relevance ===")
print_ranking_summary(ranked_by_relevance, query)

print("=== Ranking by Custom Weights ===")
print_ranking_summary(ranked_by_custom, query)
"""

# Alternative: Rank all queries at once
def rank_all_queries_simple(intent_aware_traces, queries):
    """Simple ranking for all queries"""
    all_results = {}
    
    for query in queries:
        if query in intent_aware_traces:
            intent_quotes = intent_aware_traces[query]["quotes"]["intent_quotes"]
            quotes_with_intents = [q for q in intent_quotes if len(q.get("intent", [])) > 0]
            
            if quotes_with_intents:
                # Use intent_quality ranking strategy
                ranked_quotes = rank_intent_quotes(quotes_with_intents, "intent_quality")
                all_results[query] = ranked_quotes
                
                print(f"Query: {query}")
                print(f"  Total quotes with intents: {len(quotes_with_intents)}")
                print(f"  Top quote score: {ranked_quotes[0]['intent_score']:.2f}")
                print()
    
    return all_results

# Usage example:
"""
# In your notebook, replace the existing ranking code with:

from rank_intent_quotes import rank_intent_quotes, print_ranking_summary

count = 0
for query in queries:    
    # Get intent quotes for this query
    intent_quotes = intent_aware_traces[query]["quotes"]["intent_quotes"]
    
    # Filter quotes with intents
    quotes_with_intents = [q for q in intent_quotes if len(q.get("intent", [])) > 0]
    
    if quotes_with_intents:
        # Rank the quotes based on intent
        ranked_quotes = rank_intent_quotes(quotes_with_intents, "intent_quality")
        
        # Print top 3 ranked quotes
        print(f"\n=== Top 3 ranked quotes for: {query} ===")
        for i, quote in enumerate(ranked_quotes[:3]):
            print(f"{i+1}. Score: {quote['intent_score']:.2f} | {quote['key']}")
            print(f"   Intents: {len(quote['intent'])}")
            for intent in quote['intent']:
                print(f"   - {intent}")
            print()
        
        count += len(quotes_with_intents)

print(f"Total quotes with intents processed: {count}")
""" 