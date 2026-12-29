import pandas as pd

df = pd.read_csv(r'C:\Users\dell\Downloads\Madurai_Location_Access_Integrated.csv')
bus_stops = pd.read_csv(r'C:\Users\dell\Downloads\Madurai_Bus_Stops.csv')

# Create a stop lookup
stop_lookup = {}
for idx, row in bus_stops.iterrows():
    stop_lookup[row['stop_id']] = {
        'name': str(row['stop_name']),
        'lat': float(row['latitude']) if pd.notna(row['latitude']) else None,
        'lon': float(row['longitude']) if pd.notna(row['longitude']) else None,
    }

print(f"Total unique nearest_1_stop_id in location_access: {df['nearest_1_stop_id'].nunique(dropna=True)}")
unique_stops = df[['nearest_1_stop_id', 'nearest_1_stop_name']].dropna(subset=['nearest_1_stop_id']).drop_duplicates()
for idx, row in unique_stops.iterrows():
    s_id = row['nearest_1_stop_id']
    s_name = row['nearest_1_stop_name']
    bs_info = stop_lookup.get(s_id, {})
    name_display = (s_name if pd.notna(s_name) else bs_info.get('name', 'UNKNOWN')).encode('ascii', 'replace').decode('ascii')
    print(f"  {s_id}: {name_display} (coords: {bs_info.get('lat')}, {bs_info.get('lon')})")
