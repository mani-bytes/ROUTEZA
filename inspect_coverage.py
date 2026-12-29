import pandas as pd
import json

loc_master = pd.read_csv(r'C:\Users\dell\Downloads\Madurai_Location_Master.csv')
print("=== Location Master ===")
print("Total rows:", len(loc_master))
print(loc_master['location_type'].value_counts())
print(loc_master['rural_urban'].value_counts())
print("Columns:", loc_master.columns.tolist())
print()

loc_access = pd.read_csv(r'C:\Users\dell\Downloads\Madurai_Location_Access_Integrated.csv')
print("=== Location Access Integrated ===")
print("Total rows:", len(loc_access))
print("Columns:", loc_access.columns.tolist())
print(loc_access['bus_stop_accessibility_status'].value_counts(dropna=False))
print("Non-null latitudes:", loc_access['latitude'].notna().sum())
print("Non-null nearest_1_distance_km:", loc_access['nearest_1_distance_km'].notna().sum())
print()

loc_nearby = pd.read_csv(r'C:\Users\dell\Downloads\Madurai_Locations_with_Nearby_Bus_Stops.csv')
print("=== Locations with Nearby Bus Stops ===")
print("Total rows:", len(loc_nearby))
print("Columns:", loc_nearby.columns.tolist())
print(loc_nearby['exact_name_match'].value_counts(dropna=False))
print("Matched stop count distribution:")
print(loc_nearby['matched_stop_count'].value_counts(dropna=False))
print()

bus_stops = pd.read_csv(r'C:\Users\dell\Downloads\Madurai_Bus_Stops.csv')
print("=== Bus Stops ===")
print("Total stops:", len(bus_stops))
print("Columns:", bus_stops.columns.tolist())
print(bus_stops.head(3)[['stop_id', 'stop_name', 'latitude', 'longitude']])
