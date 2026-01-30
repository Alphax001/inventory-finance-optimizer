"""
Cross-Sell Service using Apriori Algorithm
Provides market basket analysis to identify product associations and cross-selling opportunities
"""

import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules
from mlxtend.preprocessing import TransactionEncoder
from typing import List, Dict, Tuple, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def prepare_transaction_data(
    transactions: List[List[str]]
) -> pd.DataFrame:
    """
    Convert transaction basket data to one-hot encoded DataFrame for Apriori.
    
    Args:
        transactions (List[List[str]]): List of transactions, where each transaction
                                       is a list of item SKUs/names
                                       Example: [['SKU1', 'SKU2'], ['SKU1', 'SKU3', 'SKU4']]
    
    Returns:
        pd.DataFrame: One-hot encoded DataFrame suitable for Apriori algorithm
        
    Raises:
        ValueError: If transaction data is invalid
    """
    if not transactions or len(transactions) == 0:
        raise ValueError("Transaction data cannot be empty")
    
    # Filter out empty transactions
    transactions = [t for t in transactions if t and len(t) > 0]
    
    if len(transactions) == 0:
        raise ValueError("No valid transactions found")
    
    # Use TransactionEncoder to convert to one-hot encoded format
    te = TransactionEncoder()
    te_array = te.fit(transactions).transform(transactions)
    df = pd.DataFrame(te_array, columns=te.columns_)
    
    logger.info(f"Prepared {len(df)} transactions with {len(df.columns)} unique items")
    
    return df


def find_frequent_itemsets(
    transaction_df: pd.DataFrame,
    min_support: float = 0.01,
    use_colnames: bool = True,
    max_len: Optional[int] = None
) -> pd.DataFrame:
    """
    Find frequent itemsets using Apriori algorithm.
    
    Args:
        transaction_df (pd.DataFrame): One-hot encoded transaction data
        min_support (float): Minimum support threshold (default: 0.01 = 1%)
        use_colnames (bool): Whether to use column names instead of indices
        max_len (int, optional): Maximum length of itemsets to find
        
    Returns:
        pd.DataFrame: Frequent itemsets with columns:
                     - support: support value
                     - itemsets: frozenset of items
                     
    Raises:
        ValueError: If parameters are invalid
    """
    if transaction_df.empty:
        raise ValueError("Transaction DataFrame cannot be empty")
    
    if min_support <= 0 or min_support > 1:
        raise ValueError("min_support must be between 0 and 1")
    
    try:
        # Apply Apriori algorithm
        frequent_itemsets = apriori(
            transaction_df,
            min_support=min_support,
            use_colnames=use_colnames,
            max_len=max_len
        )
        
        if frequent_itemsets.empty:
            logger.warning(f"No frequent itemsets found with min_support={min_support}")
            return frequent_itemsets
        
        # Sort by support in descending order
        frequent_itemsets = frequent_itemsets.sort_values('support', ascending=False)
        
        logger.info(f"Found {len(frequent_itemsets)} frequent itemsets")
        
        return frequent_itemsets
        
    except Exception as e:
        logger.error(f"Error finding frequent itemsets: {str(e)}")
        raise


def generate_association_rules(
    frequent_itemsets: pd.DataFrame,
    metric: str = "confidence",
    min_threshold: float = 0.5
) -> pd.DataFrame:
    """
    Generate association rules from frequent itemsets.
    
    Args:
        frequent_itemsets (pd.DataFrame): Output from find_frequent_itemsets()
        metric (str): Metric to evaluate ('confidence', 'lift', 'support', 'conviction')
        min_threshold (float): Minimum threshold for the metric (default: 0.5)
        
    Returns:
        pd.DataFrame: Association rules with columns:
                     - antecedents: items in the 'if' part
                     - consequents: items in the 'then' part
                     - support: support of the rule
                     - confidence: confidence of the rule
                     - lift: lift of the rule
                     - leverage: leverage of the rule
                     - conviction: conviction of the rule
                     
    Raises:
        ValueError: If parameters are invalid
    """
    if frequent_itemsets.empty:
        logger.warning("No frequent itemsets provided for rule generation")
        return pd.DataFrame()
    
    valid_metrics = ['confidence', 'lift', 'support', 'conviction', 'leverage']
    if metric not in valid_metrics:
        raise ValueError(f"metric must be one of {valid_metrics}")
    
    try:
        # Generate association rules (mlxtend 0.24+ API)
        rules = association_rules(
            frequent_itemsets,
            metric=metric,
            min_threshold=min_threshold,
            num_itemsets=len(frequent_itemsets)  # Use all itemsets
        )
        
        if rules.empty:
            logger.warning(f"No rules found with {metric} >= {min_threshold}")
            return rules
        
        # Sort by lift (strength of association) in descending order
        rules = rules.sort_values('lift', ascending=False)
        
        # Add interpretable columns
        rules['antecedent_items'] = rules['antecedents'].apply(lambda x: ', '.join(list(x)))
        rules['consequent_items'] = rules['consequents'].apply(lambda x: ', '.join(list(x)))
        
        logger.info(f"Generated {len(rules)} association rules")
        
        return rules
        
    except Exception as e:
        logger.error(f"Error generating association rules: {str(e)}")
        raise


def analyze_cross_sell_opportunities(
    transactions: List[List[str]],
    min_support: float = 0.01,
    min_confidence: float = 0.5,
    top_n: int = 10
) -> Dict:
    """
    Complete cross-sell analysis pipeline.
    
    Args:
        transactions (List[List[str]]): List of transaction baskets
        min_support (float): Minimum support for frequent itemsets
        min_confidence (float): Minimum confidence for association rules
        top_n (int): Number of top rules to return
        
    Returns:
        Dict: Analysis results containing:
             - frequent_itemsets: DataFrame of frequent itemsets
             - rules: DataFrame of association rules
             - top_rules: Top N rules by lift
             - summary: Statistical summary
    """
    try:
        # Step 1: Prepare transaction data
        logger.info("Preparing transaction data...")
        transaction_df = prepare_transaction_data(transactions)
        
        # Step 2: Find frequent itemsets
        logger.info("Finding frequent itemsets...")
        frequent_itemsets = find_frequent_itemsets(
            transaction_df,
            min_support=min_support
        )
        
        if frequent_itemsets.empty:
            return {
                'frequent_itemsets': frequent_itemsets,
                'rules': pd.DataFrame(),
                'top_rules': pd.DataFrame(),
                'summary': {
                    'total_transactions': len(transactions),
                    'unique_items': len(transaction_df.columns),
                    'frequent_itemsets_count': 0,
                    'rules_count': 0
                }
            }
        
        # Step 3: Generate association rules
        logger.info("Generating association rules...")
        rules = generate_association_rules(
            frequent_itemsets,
            metric='confidence',
            min_threshold=min_confidence
        )
        
        # Get top N rules by lift
        top_rules = rules.head(top_n) if not rules.empty else pd.DataFrame()
        
        # Summary statistics
        summary = {
            'total_transactions': len(transactions),
            'unique_items': len(transaction_df.columns),
            'frequent_itemsets_count': len(frequent_itemsets),
            'rules_count': len(rules),
            'avg_confidence': round(rules['confidence'].mean(), 3) if not rules.empty else 0,
            'avg_lift': round(rules['lift'].mean(), 3) if not rules.empty else 0,
            'max_lift': round(rules['lift'].max(), 3) if not rules.empty else 0
        }
        
        logger.info("Cross-sell analysis completed successfully")
        
        return {
            'frequent_itemsets': frequent_itemsets,
            'rules': rules,
            'top_rules': top_rules,
            'summary': summary
        }
        
    except Exception as e:
        logger.error(f"Error in cross-sell analysis: {str(e)}")
        raise


def get_cross_sell_recommendations(
    rules: pd.DataFrame,
    target_item: str,
    top_n: int = 5
) -> List[Dict]:
    """
    Get cross-sell recommendations for a specific item.
    
    Args:
        rules (pd.DataFrame): Association rules from generate_association_rules()
        target_item (str): SKU or item name to get recommendations for
        top_n (int): Number of recommendations to return
        
    Returns:
        List[Dict]: List of recommended items with metrics
    """
    if rules.empty:
        return []
    
    # Filter rules where target_item is in antecedents
    relevant_rules = rules[rules['antecedents'].apply(lambda x: target_item in x)]
    
    if relevant_rules.empty:
        logger.info(f"No cross-sell rules found for item: {target_item}")
        return []
    
    # Sort by lift and get top N
    top_recommendations = relevant_rules.nlargest(top_n, 'lift')
    
    recommendations = []
    for _, row in top_recommendations.iterrows():
        recommendations.append({
            'recommended_items': list(row['consequents']),
            'confidence': round(row['confidence'], 3),
            'lift': round(row['lift'], 3),
            'support': round(row['support'], 3)
        })
    
    return recommendations


# Example usage
if __name__ == "__main__":
    # Sample transaction data (each list is a shopping basket)
    sample_transactions = [
        ['Laptop', 'Mouse', 'Keyboard'],
        ['Laptop', 'Mouse', 'USB Cable'],
        ['Monitor', 'HDMI Cable', 'Keyboard'],
        ['Laptop', 'Monitor', 'Mouse'],
        ['Mouse', 'Keyboard', 'USB Cable'],
        ['Laptop', 'Mouse', 'Keyboard', 'USB Cable'],
        ['Monitor', 'HDMI Cable'],
        ['Laptop', 'Mouse'],
        ['Keyboard', 'Mouse'],
        ['Laptop', 'Monitor', 'Keyboard', 'Mouse']
    ]
    
    # Run complete analysis
    results = analyze_cross_sell_opportunities(
        sample_transactions,
        min_support=0.2,
        min_confidence=0.5,
        top_n=5
    )
    
    print("\n=== CROSS-SELL ANALYSIS RESULTS ===")
    print("\nSummary:")
    for key, value in results['summary'].items():
        print(f"  {key}: {value}")
    
    print("\n\nTop Association Rules:")
    if not results['top_rules'].empty:
        print(results['top_rules'][['antecedent_items', 'consequent_items', 'confidence', 'lift']].to_string())
    
    # Get recommendations for a specific item
    print("\n\nCross-sell recommendations for 'Laptop':")
    laptop_recs = get_cross_sell_recommendations(results['rules'], 'Laptop', top_n=3)
    for i, rec in enumerate(laptop_recs, 1):
        print(f"\n{i}. Recommend: {rec['recommended_items']}")
        print(f"   Confidence: {rec['confidence']}, Lift: {rec['lift']}")
