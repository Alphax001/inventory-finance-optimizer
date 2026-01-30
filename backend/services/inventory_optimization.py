"""
Inventory Optimization Service
Provides calculations for reorder points, safety stock, and optimal order quantities
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional
from datetime import datetime, timedelta
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def calculate_reorder_point(
    avg_daily_demand: float,
    lead_time_days: int,
    safety_stock: Optional[float] = None,
    service_level: float = 0.95,
    demand_std_dev: Optional[float] = None,
    forecast_demand: Optional[pd.DataFrame] = None
) -> Dict[str, float]:
    """
    Calculate the reorder point for inventory management.
    
    Reorder Point = (Average Daily Demand × Lead Time) + Safety Stock
    
    If forecast data is provided, uses forecasted demand during lead time period.
    If safety_stock is not provided, calculates it based on service level and demand variability.
    
    Args:
        avg_daily_demand (float): Average daily demand for the item
        lead_time_days (int): Lead time in days for replenishment
        safety_stock (float, optional): Pre-calculated safety stock quantity
        service_level (float): Desired service level (default: 0.95 = 95%)
        demand_std_dev (float, optional): Standard deviation of daily demand
        forecast_demand (pd.DataFrame, optional): Forecast data with 'date' and 'predicted_demand' columns
        
    Returns:
        Dict[str, float]: Dictionary containing:
                         - reorder_point: The calculated reorder point
                         - lead_time_demand: Expected demand during lead time
                         - safety_stock: Safety stock quantity
                         - service_level: Service level used
                         
    Raises:
        ValueError: If input parameters are invalid
    """
    if avg_daily_demand < 0:
        raise ValueError("Average daily demand cannot be negative")
    
    if lead_time_days < 0:
        raise ValueError("Lead time cannot be negative")
    
    if service_level <= 0 or service_level >= 1:
        raise ValueError("Service level must be between 0 and 1")
    
    # Calculate lead time demand
    if forecast_demand is not None and not forecast_demand.empty:
        # Use forecast data for lead time period
        lead_time_forecast = forecast_demand.head(lead_time_days)
        lead_time_demand = lead_time_forecast['predicted_demand'].sum()
        logger.info(f"Using forecast data for lead time demand: {lead_time_demand:.2f}")
    else:
        # Use average daily demand
        lead_time_demand = avg_daily_demand * lead_time_days
        logger.info(f"Using average daily demand for lead time: {lead_time_demand:.2f}")
    
    # Calculate or use provided safety stock
    if safety_stock is None:
        safety_stock = calculate_safety_stock(
            avg_daily_demand=avg_daily_demand,
            lead_time_days=lead_time_days,
            service_level=service_level,
            demand_std_dev=demand_std_dev
        )
        logger.info(f"Calculated safety stock: {safety_stock:.2f}")
    else:
        logger.info(f"Using provided safety stock: {safety_stock:.2f}")
    
    # Calculate reorder point
    reorder_point = lead_time_demand + safety_stock
    
    return {
        'reorder_point': round(reorder_point, 2),
        'lead_time_demand': round(lead_time_demand, 2),
        'safety_stock': round(safety_stock, 2),
        'service_level': service_level
    }


def calculate_safety_stock(
    avg_daily_demand: float,
    lead_time_days: int,
    service_level: float = 0.95,
    demand_std_dev: Optional[float] = None,
    lead_time_std_dev: Optional[int] = None
) -> float:
    """
    Calculate safety stock based on service level and demand variability.
    
    Safety Stock = Z-score × σ × √Lead Time
    where Z-score corresponds to the desired service level
    
    Args:
        avg_daily_demand (float): Average daily demand
        lead_time_days (int): Lead time in days
        service_level (float): Desired service level (0.95 = 95%, 0.99 = 99%)
        demand_std_dev (float, optional): Standard deviation of daily demand
                                         If not provided, assumes 20% of avg demand
        lead_time_std_dev (int, optional): Standard deviation of lead time
                                          If not provided, assumes 0 (constant lead time)
        
    Returns:
        float: Calculated safety stock quantity
    """
    # Z-scores for common service levels
    z_scores = {
        0.80: 0.84,
        0.85: 1.04,
        0.90: 1.28,
        0.95: 1.65,
        0.97: 1.88,
        0.99: 2.33,
        0.995: 2.58,
        0.999: 3.09
    }
    
    # Get Z-score (use closest service level if exact match not found)
    z_score = z_scores.get(service_level)
    if z_score is None:
        # Find closest service level
        closest_level = min(z_scores.keys(), key=lambda x: abs(x - service_level))
        z_score = z_scores[closest_level]
        logger.warning(f"Service level {service_level} not in lookup. Using {closest_level} (Z={z_score})")
    
    # Estimate demand std dev if not provided (assume 20% coefficient of variation)
    if demand_std_dev is None:
        demand_std_dev = avg_daily_demand * 0.20
        logger.info(f"Estimated demand std dev: {demand_std_dev:.2f}")
    
    # Calculate safety stock
    if lead_time_std_dev and lead_time_std_dev > 0:
        # Variable lead time formula
        safety_stock = z_score * np.sqrt(
            (lead_time_days * demand_std_dev**2) + 
            (avg_daily_demand**2 * lead_time_std_dev**2)
        )
    else:
        # Fixed lead time formula
        safety_stock = z_score * demand_std_dev * np.sqrt(lead_time_days)
    
    return max(0, safety_stock)  # Ensure non-negative


def calculate_economic_order_quantity(
    annual_demand: float,
    ordering_cost: float,
    holding_cost_per_unit: float
) -> Dict[str, float]:
    """
    Calculate Economic Order Quantity (EOQ) - optimal order quantity to minimize total costs.
    
    EOQ = √((2 × Annual Demand × Ordering Cost) / Holding Cost per Unit)
    
    Args:
        annual_demand (float): Annual demand for the item
        ordering_cost (float): Fixed cost per order
        holding_cost_per_unit (float): Annual cost to hold one unit in inventory
        
    Returns:
        Dict[str, float]: Dictionary containing:
                         - eoq: Economic Order Quantity
                         - total_annual_cost: Total annual inventory cost
                         - number_of_orders: Number of orders per year
                         - time_between_orders_days: Days between orders
    """
    if annual_demand <= 0:
        raise ValueError("Annual demand must be positive")
    if ordering_cost <= 0:
        raise ValueError("Ordering cost must be positive")
    if holding_cost_per_unit <= 0:
        raise ValueError("Holding cost must be positive")
    
    # Calculate EOQ
    eoq = np.sqrt((2 * annual_demand * ordering_cost) / holding_cost_per_unit)
    
    # Calculate related metrics
    number_of_orders = annual_demand / eoq
    time_between_orders_days = 365 / number_of_orders
    
    # Total annual cost = Ordering cost + Holding cost
    annual_ordering_cost = number_of_orders * ordering_cost
    annual_holding_cost = (eoq / 2) * holding_cost_per_unit
    total_annual_cost = annual_ordering_cost + annual_holding_cost
    
    return {
        'eoq': round(eoq, 2),
        'total_annual_cost': round(total_annual_cost, 2),
        'number_of_orders': round(number_of_orders, 2),
        'time_between_orders_days': round(time_between_orders_days, 2),
        'annual_ordering_cost': round(annual_ordering_cost, 2),
        'annual_holding_cost': round(annual_holding_cost, 2)
    }


def calculate_inventory_turnover(
    cost_of_goods_sold: float,
    average_inventory_value: float
) -> Dict[str, float]:
    """
    Calculate inventory turnover ratio and days in inventory.
    
    Args:
        cost_of_goods_sold (float): Annual cost of goods sold
        average_inventory_value (float): Average inventory value
        
    Returns:
        Dict[str, float]: Dictionary containing:
                         - inventory_turnover: Turnover ratio
                         - days_in_inventory: Average days inventory is held
    """
    if average_inventory_value <= 0:
        raise ValueError("Average inventory value must be positive")
    
    turnover = cost_of_goods_sold / average_inventory_value
    days_in_inventory = 365 / turnover if turnover > 0 else 0
    
    return {
        'inventory_turnover': round(turnover, 2),
        'days_in_inventory': round(days_in_inventory, 2)
    }


def optimize_inventory_parameters(
    historical_demand: pd.DataFrame,
    unit_cost: float,
    ordering_cost: float = 50.0,
    holding_cost_rate: float = 0.25,
    lead_time_days: int = 7,
    service_level: float = 0.95
) -> Dict:
    """
    Complete inventory optimization providing all key parameters.
    
    Args:
        historical_demand (pd.DataFrame): Historical demand data with 'date' and 'quantity' columns
        unit_cost (float): Cost per unit
        ordering_cost (float): Fixed cost per order
        holding_cost_rate (float): Annual holding cost as % of unit cost (default: 0.25 = 25%)
        lead_time_days (int): Lead time in days
        service_level (float): Desired service level
        
    Returns:
        Dict: Complete inventory optimization parameters
    """
    # Calculate demand statistics
    daily_demand = historical_demand['quantity'].values
    avg_daily_demand = daily_demand.mean()
    demand_std_dev = daily_demand.std()
    annual_demand = avg_daily_demand * 365
    
    # Calculate holding cost per unit
    holding_cost_per_unit = unit_cost * holding_cost_rate
    
    # Calculate EOQ
    eoq_results = calculate_economic_order_quantity(
        annual_demand=annual_demand,
        ordering_cost=ordering_cost,
        holding_cost_per_unit=holding_cost_per_unit
    )
    
    # Calculate reorder point
    reorder_results = calculate_reorder_point(
        avg_daily_demand=avg_daily_demand,
        lead_time_days=lead_time_days,
        service_level=service_level,
        demand_std_dev=demand_std_dev
    )
    
    return {
        'demand_metrics': {
            'avg_daily_demand': round(avg_daily_demand, 2),
            'demand_std_dev': round(demand_std_dev, 2),
            'annual_demand': round(annual_demand, 2)
        },
        'eoq_results': eoq_results,
        'reorder_point_results': reorder_results,
        'input_parameters': {
            'unit_cost': unit_cost,
            'ordering_cost': ordering_cost,
            'holding_cost_rate': holding_cost_rate,
            'lead_time_days': lead_time_days,
            'service_level': service_level
        }
    }

def calculate_expiry_risk_score(
    expiry_date: datetime,
    current_quantity: int,
    avg_daily_demand: float,
    shelf_life_days: Optional[int] = None,
    current_date: Optional[datetime] = None
) -> Dict:
    """
    Calculate the expiry risk score for perishable inventory items.
    
    The risk score is based on:
    - Days remaining until expiry
    - Inventory turnover rate (quantity vs. demand)
    - Percentage of shelf life consumed
    
    Risk Score Scale:
    - 0-20: Low Risk (green) - sufficient time to sell
    - 21-50: Medium Risk (yellow) - monitor closely
    - 51-80: High Risk (orange) - take action soon
    - 81-100: Critical Risk (red) - immediate action required
    
    Args:
        expiry_date (datetime): The expiration date of the inventory batch
        current_quantity (int): Current quantity in stock
        avg_daily_demand (float): Average daily demand/sales rate
        shelf_life_days (int, optional): Total shelf life in days (for context)
        current_date (datetime, optional): Current date (defaults to today)
        
    Returns:
        Dict: Dictionary containing:
             - risk_score: Overall risk score (0-100)
             - risk_level: Risk category (Low, Medium, High, Critical)
             - days_until_expiry: Days remaining until expiry
             - estimated_days_to_sell: Days needed to sell current quantity
             - sellthrough_ratio: Ratio of time needed vs. time available
             - shelf_life_consumed_pct: Percentage of shelf life already consumed
             - recommended_action: Suggested action to take
             
    Raises:
        ValueError: If input parameters are invalid
    """
    if current_quantity < 0:
        raise ValueError("Current quantity cannot be negative")
    
    if avg_daily_demand < 0:
        raise ValueError("Average daily demand cannot be negative")
    
    # Example 4: Calculate expiry risk score
    print("\n=== EXPIRY RISK ANALYSIS ===")
    expiry_risk = calculate_expiry_risk_score(
        expiry_date=datetime.now() + timedelta(days=5),
        current_quantity=100,
        avg_daily_demand=15,
        shelf_life_days=30
    )
    print(f"Risk Score: {expiry_risk['risk_score']} ({expiry_risk['risk_level']})")
    print(f"Days Until Expiry: {expiry_risk['days_until_expiry']}")
    print(f"Days to Sell: {expiry_risk['estimated_days_to_sell']}")
    print(f"Action: {expiry_risk['recommended_action']}")
    
    # Example 5: Batch expiry risk analysis
    print("\n=== BATCH EXPIRY RISK ANALYSIS ===")
    batch_items = pd.DataFrame({
        'sku': ['SKU-001', 'SKU-002', 'SKU-003', 'SKU-004'],
        'expiry_date': [
            datetime.now() + timedelta(days=2),
            datetime.now() + timedelta(days=10),
            datetime.now() + timedelta(days=30),
            datetime.now() - timedelta(days=1)
        ],
        'current_quantity': [50, 100, 75, 20],
        'avg_daily_demand': [5, 8, 3, 2],
        'shelf_life_days': [30, 60, 90, 30]
    })
    
    batch_analysis = batch_expiry_risk_analysis(batch_items)
    print(batch_analysis[['sku', 'risk_score', 'risk_level', 'days_until_expiry', 'recommended_action']].to_string())
    
    # Use current date if not provided
    if current_date is None:
        current_date = datetime.now()
    
    # Ensure dates are datetime objects
    if isinstance(expiry_date, str):
        expiry_date = pd.to_datetime(expiry_date)
    if isinstance(current_date, str):
        current_date = pd.to_datetime(current_date)
    
    # Calculate days until expiry
    days_until_expiry = (expiry_date - current_date).days
    
    # Handle expired items
    if days_until_expiry < 0:
        return {
            'risk_score': 100,
            'risk_level': 'Critical',
            'days_until_expiry': days_until_expiry,
            'estimated_days_to_sell': None,
            'sellthrough_ratio': None,
            'shelf_life_consumed_pct': 100,
            'recommended_action': 'EXPIRED - Remove from inventory immediately'
        }
    
    # Calculate estimated days to sell current quantity
    if avg_daily_demand > 0:
        estimated_days_to_sell = current_quantity / avg_daily_demand
    else:
        estimated_days_to_sell = float('inf')
    
    # Calculate sellthrough ratio (how much time needed vs. available)
    if days_until_expiry > 0:
        sellthrough_ratio = estimated_days_to_sell / days_until_expiry
    else:
        sellthrough_ratio = float('inf')
    
    # Calculate shelf life consumed percentage
    if shelf_life_days and shelf_life_days > 0:
        days_elapsed = shelf_life_days - days_until_expiry
        shelf_life_consumed_pct = (days_elapsed / shelf_life_days) * 100
    else:
        shelf_life_consumed_pct = None
    
    # Calculate risk score components
    
    # Component 1: Time urgency (0-40 points)
    if days_until_expiry == 0:
        time_score = 40
    elif days_until_expiry <= 3:
        time_score = 35
    elif days_until_expiry <= 7:
        time_score = 25
    elif days_until_expiry <= 14:
        time_score = 15
    elif days_until_expiry <= 30:
        time_score = 5
    else:
        time_score = 0
    
    # Component 2: Sellthrough pressure (0-40 points)
    if sellthrough_ratio == float('inf'):
        sellthrough_score = 40  # Can't sell if no demand
    elif sellthrough_ratio >= 2.0:
        sellthrough_score = 40
    elif sellthrough_ratio >= 1.5:
        sellthrough_score = 35
    elif sellthrough_ratio >= 1.0:
        sellthrough_score = 25
    elif sellthrough_ratio >= 0.8:
        sellthrough_score = 15
    elif sellthrough_ratio >= 0.5:
        sellthrough_score = 5
    else:
        sellthrough_score = 0
    
    # Component 3: Shelf life consumed (0-20 points)
    if shelf_life_consumed_pct is not None:
        if shelf_life_consumed_pct >= 90:
            shelf_life_score = 20
        elif shelf_life_consumed_pct >= 75:
            shelf_life_score = 15
        elif shelf_life_consumed_pct >= 50:
            shelf_life_score = 10
        elif shelf_life_consumed_pct >= 25:
            shelf_life_score = 5
        else:
            shelf_life_score = 0
    else:
        shelf_life_score = 0
    
    # Calculate total risk score
    risk_score = min(100, time_score + sellthrough_score + shelf_life_score)
    
    # Determine risk level
    if risk_score >= 81:
        risk_level = 'Critical'
    elif risk_score >= 51:
        risk_level = 'High'
    elif risk_score >= 21:
        risk_level = 'Medium'
    else:
        risk_level = 'Low'
    
    # Recommended actions
    if risk_score >= 81:
        action = 'URGENT: Apply deep discount, bundle with other items, or donate'
    elif risk_score >= 51:
        action = 'Promote with discount, increase visibility, or cross-sell'
    elif risk_score >= 21:
        action = 'Monitor closely, consider moderate promotion'
    else:
        action = 'Continue normal operations, monitor expiry date'
    
    return {
        'risk_score': round(risk_score, 2),
        'risk_level': risk_level,
        'days_until_expiry': days_until_expiry,
        'estimated_days_to_sell': round(estimated_days_to_sell, 2) if estimated_days_to_sell != float('inf') else None,
        'sellthrough_ratio': round(sellthrough_ratio, 2) if sellthrough_ratio != float('inf') else None,
        'shelf_life_consumed_pct': round(shelf_life_consumed_pct, 2) if shelf_life_consumed_pct is not None else None,
        'recommended_action': action
    }


def batch_expiry_risk_analysis(
    inventory_items: pd.DataFrame,
    current_date: Optional[datetime] = None
) -> pd.DataFrame:
    """
    Analyze expiry risk for multiple inventory items.
    
    Args:
        inventory_items (pd.DataFrame): DataFrame with columns:
                                       - expiry_date
                                       - current_quantity
                                       - avg_daily_demand
                                       - shelf_life_days (optional)
        current_date (datetime, optional): Current date for analysis
        
    Returns:
        pd.DataFrame: Original data with added risk analysis columns
    """
    if inventory_items.empty:
        return inventory_items
    
    required_cols = ['expiry_date', 'current_quantity', 'avg_daily_demand']
    for col in required_cols:
        if col not in inventory_items.columns:
            raise ValueError(f"Missing required column: {col}")
    
    # Calculate risk for each item
    results = []
    for _, row in inventory_items.iterrows():
        risk_data = calculate_expiry_risk_score(
            expiry_date=row['expiry_date'],
            current_quantity=row['current_quantity'],
            avg_daily_demand=row['avg_daily_demand'],
            shelf_life_days=row.get('shelf_life_days'),
            current_date=current_date
        )
        results.append(risk_data)
    
    # Combine with original data
    risk_df = pd.DataFrame(results)
    result = pd.concat([inventory_items.reset_index(drop=True), risk_df], axis=1)
    
    # Sort by risk score (highest risk first)
    result = result.sort_values('risk_score', ascending=False)
    
    logger.info(f"Analyzed expiry risk for {len(result)} items")
    
    return result



# Example usage
if __name__ == "__main__":
    # Example 1: Calculate reorder point with basic parameters
    print("=== REORDER POINT CALCULATION ===")
    rop = calculate_reorder_point(
        avg_daily_demand=50,
        lead_time_days=7,
        service_level=0.95,
        demand_std_dev=10
    )
    print(f"Reorder Point: {rop['reorder_point']}")
    print(f"Lead Time Demand: {rop['lead_time_demand']}")
    print(f"Safety Stock: {rop['safety_stock']}")
    
    # Example 2: Calculate EOQ
    print("\n=== ECONOMIC ORDER QUANTITY ===")
    eoq = calculate_economic_order_quantity(
        annual_demand=18250,  # 50 units/day × 365 days
        ordering_cost=50,
        holding_cost_per_unit=25  # $100 unit cost × 25% holding rate
    )
    print(f"Optimal Order Quantity: {eoq['eoq']} units")
    print(f"Number of Orders/Year: {eoq['number_of_orders']}")
    print(f"Days Between Orders: {eoq['time_between_orders_days']}")
    
    # Example 3: Complete optimization with historical data
    print("\n=== COMPLETE INVENTORY OPTIMIZATION ===")
    sample_demand = pd.DataFrame({
        'date': pd.date_range(start='2025-01-01', periods=90, freq='D'),
        'quantity': np.random.poisson(50, 90)  # Simulated demand
    })
    
    optimization = optimize_inventory_parameters(
        historical_demand=sample_demand,
        unit_cost=100,
        ordering_cost=50,
        holding_cost_rate=0.25,
        lead_time_days=7,
        service_level=0.95
    )
    
    print(f"Average Daily Demand: {optimization['demand_metrics']['avg_daily_demand']}")
    print(f"Optimal Order Quantity: {optimization['eoq_results']['eoq']}")
    print(f"Reorder Point: {optimization['reorder_point_results']['reorder_point']}")
    print(f"Safety Stock: {optimization['reorder_point_results']['safety_stock']}")
