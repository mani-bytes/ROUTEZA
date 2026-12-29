import pandas as pd

df = pd.read_csv(r'C:\Users\dell\Downloads\Madurai_Location_Access_Integrated.csv')
print("Unique nearest_1_stop_id count:", df['nearest_1_stop_id'].nunique(dropna=True))
print("Sample stop IDs and names:")
print(df[['nearest_1_stop_id', 'nearest_1_stop_name', 'nearest_1_distance_km']].dropna().head(10))

bus_stops = pd.read_csv(r'C:\Users\dell\Downloads\Madurai_Bus_Stops.csv')
print("\nBus stops count:", len(bus_stops))
print(bus_stops[['stop_id', 'stop_name']].head(10))

# Check how stop_id in df matches bus_stops['stop_id']
matched = df['nearest_1_stop_id'].isin(bus_stops['stop_id'])
print(f"\nMatched stop IDs: {matched.sum()} / {len(df)}")
