import numpy as np
import pandas as pd


def inverse_minmax(series: pd.Series) -> pd.Series:
    """Perform inverse min-max normalization for 'lower-is-better' criteria (e.g. travel time, transfers, fare).
    
    Formula:
        normalized_score = 1 - ((value - min) / (max - min))
        
    Properties:
        - If all non-null values are identical (min == max), assigns 1.0 to avoid division by zero.
        - If series has no numeric/valid entries, returns NaN series.
        - Lower values map to higher scores (best = 1.0, worst = 0.0).
        
    Args:
        series: Pandas Series of values to normalize.
        
    Returns:
        Pandas Series of normalized scores in range [0.0, 1.0].
    """
    numeric_series = pd.to_numeric(series, errors="coerce")
    if numeric_series.notna().sum() == 0:
        return pd.Series(np.nan, index=series.index)
        
    lo = numeric_series.min()
    hi = numeric_series.max()
    
    if lo == hi:
        # All available candidates have identical value; assign equal score 1.0
        return pd.Series(1.0, index=series.index)
        
    return 1.0 - ((numeric_series - lo) / (hi - lo))


def direct_minmax(series: pd.Series) -> pd.Series:
    """Perform direct min-max normalization for 'higher-is-better' criteria (e.g. reliability score).
    
    Formula:
        normalized_score = (value - min) / (max - min)
        
    Properties:
        - If all non-null values are identical (min == max), assigns 1.0 to avoid division by zero.
        - If series has no numeric/valid entries, returns NaN series.
        - Higher values map to higher scores (best = 1.0, worst = 0.0).
        
    Args:
        series: Pandas Series of values to normalize.
        
    Returns:
        Pandas Series of normalized scores in range [0.0, 1.0].
    """
    numeric_series = pd.to_numeric(series, errors="coerce")
    if numeric_series.notna().sum() == 0:
        return pd.Series(np.nan, index=series.index)
        
    lo = numeric_series.min()
    hi = numeric_series.max()
    
    if lo == hi:
        # All available candidates have identical value; assign equal score 1.0
        return pd.Series(1.0, index=series.index)
        
    return (numeric_series - lo) / (hi - lo)
