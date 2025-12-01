"""
NexSupply Mock Data Generator
- Generates realistic synthetic transaction data for demo purposes.
- Helps populate the analysis_logs table to make the dashboard look active.
"""

import pandas as pd
import random
from datetime import datetime, timedelta
from utils.postgres_db import insert_analysis_log

PRODUCTS = [
    "Wireless Bluetooth Earbuds", "Organic Cotton Yoga Mat", "Stainless Steel Water Bottle",
    "Silicone Kitchen Spatula Set", "LED Desk Lamp with Wireless Charger", "Portable Laptop Stand",
    "Ceramic Coffee Mug Set", "Bamboo Toothbrush (10 Pack)", "Microfiber Cleaning Cloths",
    "Resistance Bands for Workout"
]

ORIGINS = ["China", "Vietnam", "South Korea", "India", "Thailand"]
DESTINATIONS = ["United States", "Canada", "United Kingdom", "Germany", "Australia"]

def generate_mock_data(count=50):
    """
    Generates and inserts mock analysis logs into the database.
    
    Args:
        count (int): Number of mock entries to generate.
    """
    generated_count = 0
    
    for _ in range(count):
        product = random.choice(PRODUCTS)
        origin = random.choice(ORIGINS)
        destination = random.choice(DESTINATIONS)
        
        # Realistic pricing simulation
        base_price = random.uniform(2.0, 25.0)
        quantity = random.choice([500, 1000, 2000, 5000])
        fob_price = base_price * (1 - (quantity / 10000) * 0.1) # Volume discount
        retail_price = fob_price * random.uniform(3.5, 5.0)
        
        landed_cost = fob_price * random.uniform(1.15, 1.35) # +15-35% for shipping/duty
        margin = ((retail_price - landed_cost) / retail_price) * 100
        
        success_prob = random.uniform(40, 95)
        
        # Random timestamp within last 30 days
        days_ago = random.randint(0, 30)
        timestamp = datetime.now() - timedelta(days=days_ago)
        
        try:
            insert_analysis_log(
                user_input=f"Import {quantity} {product} from {origin} to {destination}",
                user_email="demo@nexsupply.io",
                product_name=product,
                origin_country=origin,
                destination_country=destination,
                quantity=str(quantity),
                target_retail_price=round(retail_price, 2),
                target_retail_currency="USD",
                landed_cost_per_unit=round(landed_cost, 2),
                net_margin_percent=round(margin, 1),
                success_probability=round(success_prob, 1),
                overall_risk_score=int(100 - success_prob),
                price_risk=random.randint(10, 40),
                lead_time_risk=random.randint(10, 40),
                compliance_risk=random.randint(10, 40),
                reputation_risk=random.randint(10, 40),
                verdict="Go" if margin > 25 and success_prob > 70 else ("Conditional Go" if margin > 15 else "No-Go"),
                used_fallbacks=["mock_data_generator"],
                reference_transaction_count=random.randint(0, 50),
                full_result={"mock": True},
                status="success"
            )
            generated_count += 1
        except Exception as e:
            print(f"Failed to insert mock data: {e}")
            
    return generated_count