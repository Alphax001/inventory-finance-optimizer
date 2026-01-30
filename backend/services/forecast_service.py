"""
Demand Forecasting Service using Prophet
Provides time series forecasting for inventory demand prediction
"""

import pandas as pd
from prophet import Prophet
from typing import Dict, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def forecast_demand(
    historical_data: pd.DataFrame,
    periods: int = 30,
    sku: Optional[str] = None
) -> pd.DataFrame:
    """
    Forecast the next N days of demand for a given SKU using Facebook Prophet.
    
    Args:
        historical_data (pd.DataFrame): DataFrame with 'date' and 'quantity' columns
                                       - date: datetime column
                                       - quantity: numeric demand values
        periods (int): Number of days to forecast (default: 30)
        sku (str, optional): SKU identifier for logging purposes
        
    Returns:
        pd.DataFrame: Forecast DataFrame with columns:
                     - ds: date
                     - yhat: predicted demand
                     - yhat_lower: lower confidence interval
                     - yhat_upper: upper confidence interval
                     
    Raises:
        ValueError: If input data is invalid or insufficient
    """
    
    # Validate input
    if historical_data is None or historical_data.empty:
        raise ValueError("Historical data cannot be empty")
    
    if 'date' not in historical_data.columns or 'quantity' not in historical_data.columns:
        raise ValueError("DataFrame must contain 'date' and 'quantity' columns")
    
    if len(historical_data) < 2:
        raise ValueError("Need at least 2 data points for forecasting")
    
    # Prepare data for Prophet (requires 'ds' and 'y' columns)
    df_prophet = historical_data.copy()
    df_prophet = df_prophet.rename(columns={'date': 'ds', 'quantity': 'y'})
    
    # Ensure ds is datetime
    df_prophet['ds'] = pd.to_datetime(df_prophet['ds'])
    
    # Sort by date
    df_prophet = df_prophet.sort_values('ds')
    
    # Remove duplicates, keeping the last entry for each date
    df_prophet = df_prophet.drop_duplicates(subset=['ds'], keep='last')
    
    # Ensure y is numeric and handle negatives
    df_prophet['y'] = pd.to_numeric(df_prophet['y'], errors='coerce')
    df_prophet['y'] = df_prophet['y'].clip(lower=0)  # Demand cannot be negative
    
    # Drop any rows with NaN values
    df_prophet = df_prophet.dropna()
    
    if len(df_prophet) < 2:
        raise ValueError("Insufficient valid data points after cleaning")
    
    try:
        # Initialize Prophet model
        model = Prophet(
            daily_seasonality=True,
            weekly_seasonality=True,
            yearly_seasonality='auto',
            seasonality_mode='multiplicative',
            interval_width=0.95,  # 95% confidence interval
            changepoint_prior_scale=0.05  # Flexibility in trend changes
        )
        
        # Fit the model
        logger.info(f"Training Prophet model for SKU: {sku or 'unknown'}")
        model.fit(df_prophet)
        
        # Create future dataframe
        future = model.make_future_dataframe(periods=periods, freq='D')
        
        # Make predictions
        forecast = model.predict(future)
        
        # Get only the future predictions (last 'periods' rows)
        forecast_future = forecast.tail(periods).copy()
        
        # Ensure predictions are non-negative
        forecast_future['yhat'] = forecast_future['yhat'].clip(lower=0)
        forecast_future['yhat_lower'] = forecast_future['yhat_lower'].clip(lower=0)
        forecast_future['yhat_upper'] = forecast_future['yhat_upper'].clip(lower=0)
        
        # Select relevant columns
        result = forecast_future[['ds', 'yhat', 'yhat_lower', 'yhat_upper']].reset_index(drop=True)
        
        # Rename for clarity
        result = result.rename(columns={
            'ds': 'date',
            'yhat': 'predicted_demand',
            'yhat_lower': 'lower_bound',
            'yhat_upper': 'upper_bound'
        })
        
        logger.info(f"Forecast completed for {periods} days. SKU: {sku or 'unknown'}")
        
        return result
        
    except Exception as e:
        logger.error(f"Error during forecasting for SKU {sku or 'unknown'}: {str(e)}")
        raise


def get_forecast_summary(forecast_df: pd.DataFrame) -> Dict[str, float]:
    """
    Get summary statistics from forecast results.
    
    Args:
        forecast_df (pd.DataFrame): Forecast DataFrame from forecast_demand()
        
    Returns:
        Dict[str, float]: Summary statistics including:
                         - avg_predicted_demand
                         - total_predicted_demand
                         - max_predicted_demand
                         - min_predicted_demand
    """
    summary = {
        'avg_predicted_demand': round(forecast_df['predicted_demand'].mean(), 2),
        'total_predicted_demand': round(forecast_df['predicted_demand'].sum(), 2),
        'max_predicted_demand': round(forecast_df['predicted_demand'].max(), 2),
        'min_predicted_demand': round(forecast_df['predicted_demand'].min(), 2),
        'forecast_period_days': len(forecast_df)
    }
    
    return summary


# Example usage
if __name__ == "__main__":
    # Sample historical data
    sample_data = pd.DataFrame({
        'date': pd.date_range(start='2025-01-01', periods=90, freq='D'),
        'quantity': [100 + i % 20 + (i // 7) * 5 for i in range(90)]  # Simulated demand with trends
    })
    
    # Forecast next 30 days
    forecast = forecast_demand(sample_data, periods=30, sku='SAMPLE-SKU-001')
    
    print("\nForecast Results:")
    print(forecast.head(10))
    
    print("\nForecast Summary:")
    summary = get_forecast_summary(forecast)
    for key, value in summary.items():
        print(f"{key}: {value}")
