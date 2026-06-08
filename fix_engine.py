import time
import pandas as pd
from datetime import datetime

class FIXMessageParser:
    @staticmethod
    def decode_raw_fix(raw_string):
        clean_string = raw_string.replace('|', '\x01').strip('\x01')
        fields = clean_string.split('\x01')
        fix_matrix = {}
        for field in fields:
            if '=' in field:
                tag, value = field.split('=', 1)
                fix_matrix[int(tag)] = value
        return fix_matrix

    @staticmethod
    def encode_fix_message(tag_dict):
        if 52 not in tag_dict:
            tag_dict[52] = datetime.utcnow().strftime('%Y%m%d-%H:%M:%S.%f')[:-3]
        fix_string = ""
        for tag in sorted(tag_dict.keys()):
            fix_string += f"{tag}={tag_dict[tag]}|"
        return fix_string


class OrderStateTracker:
    def __init__(self):
        self.active_orders = {}

    def process_inbound_fix(self, raw_message):
        parsed_fields = FIXMessageParser.decode_raw_fix(raw_message)
        msg_type = parsed_fields.get(35)
        
        if msg_type == "D": 
            cl_ord_id = parsed_fields.get(11)     
            symbol = parsed_fields.get(55)        
            side = "BUY" if parsed_fields.get(54) == "1" else "SELL"
            quantity = int(parsed_fields.get(38)) 
            price = float(parsed_fields.get(44))  
            
            self.active_orders[cl_ord_id] = {
                "symbol": symbol, "side": side, "quantity": quantity,
                "price": price, "status": "0", "cum_qty": 0, "avg_px": 0.0
            }
            return cl_ord_id, self.active_orders[cl_ord_id]
        return None, None

    def generate_execution_report(self, cl_ord_id, fill_qty, match_price):
        order = self.active_orders[cl_ord_id]
        order["cum_qty"] += fill_qty
        
        # Calculate running running average price matrix
        order["avg_px"] = match_price if order["avg_px"] == 0 else ((order["avg_px"] * (order["cum_qty"] - fill_qty)) + (match_price * fill_qty)) / order["cum_qty"]
        order["status"] = "2" if order["cum_qty"] >= order["quantity"] else "1"

        report_fields = {
            8: "FIX.4.2", 35: "8", 11: cl_ord_id, 37: f"EXEC_{int(time.time())}",
            150: order["status"], 39: order["status"], 55: order["symbol"],
            54: "1" if order["side"] == "BUY" else "2", 38: order["quantity"],
            14: order["cum_qty"], 44: order["price"], 6: round(order["avg_px"], 4)
        }
        return FIXMessageParser.encode_fix_message(report_fields), order["status"]


class SmartOrderRouter:
    """
    Smart Order Router (SOR) Core.
    Queries liquidity across fragmented order books to achieve optimal blended execution execution.
    """
    def __init__(self):
        # Simulated fragmented execution venues for AAPL
        self.venue_lit_exchange = {"price": 182.45, "liquidity": 30000}  # Public Lit Exchange
        self.venue_dark_pool = {"price": 182.40, "liquidity": 15000}     # Midpoint Dark Pool (Better price, lower size)
        self.venue_fallback = {"price": 182.50, "liquidity": 100000}    # Wholesale Fallback

    def route_order(self, cl_ord_id, order_details, tracker):
        print(f"\n[SOR START] Slicing block order {cl_ord_id} across available liquidity vectors...")
        
        target_qty = order_details["quantity"]
        remaining_qty = target_qty
        limit_price = order_details["price"]
        
        venues = [
            {"name": "DARK_POOL_BETA", "data": self.venue_dark_pool},
            {"name": "LIT_EXCHANGE_ALPHA", "data": self.venue_lit_exchange},
            {"name": "WHOLESALE_FALLBACK", "data": self.venue_fallback}
        ]
        
        # Sort venues by cheapest available execution price (Price-Time Priority)
        venues = sorted(venues, key=lambda x: x["data"]["price"])
        
        for venue in venues:
            if remaining_qty <= 0:
                break
                
            v_name = venue["name"]
            v_price = venue["data"]["price"]
            v_liquidity = venue["data"]["liquidity"]
            
            if v_price > limit_price:
                print(f" [SKIPPED] {v_name} price (${v_price}) exceeds client limit price (${limit_price}).")
                continue
                
            # Determine max fill capability at this specific execution hub
            fill_alloc = min(remaining_qty, v_liquidity)
            if fill_alloc > 0:
                remaining_qty -= fill_alloc
                print(f" [SWEEP] Routed {fill_alloc:,} shares to {v_name} @ ${v_price:.2f}")
                
                # Generate a protocol execution report for this slice
                report, status = tracker.generate_execution_report(cl_ord_id, fill_alloc, v_price)
                print(f"         Outbound FIX Report: {report}")
                
        if remaining_qty > 0:
            print(f"[WARNING] Block partially unfilled. Outstanding residual size: {remaining_qty:,} shares.")
        else:
            print(f"[SOR SUCCESS] Block order completed entirely.")


# ==========================================
# RUNTIME LIQUIDITY SWEEP MATCHING
# ==========================================
if __name__ == "__main__":
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Booting AeroFIX High-Throughput Routing Engine...")
    
    order_tracker = OrderStateTracker()
    sor_engine = SmartOrderRouter()
    
    # Inbound raw block buy order for 50,000 shares of Apple with a cap of $182.50
    client_raw_fix = "8=FIX.4.2|35=D|11=ORD_BLOCK_99|55=AAPL|54=1|38=50000|44=182.50|"
    
    print("\n" + "="*95)
    print("                     INBOUND FRONT-OFFICE WIRE MESSAGE")
    print("="*95)
    print(f"Raw Wire Payload: {client_raw_fix}")
    
    # 1. Parse and initialize active order line state
    cl_ord_id, details = order_tracker.process_inbound_fix(client_raw_fix)
    print(f"\n[INGESTION] Order Parsed into Ledger. Status: PENDING_NEW. Target Size: {details['quantity']:,} shares.")
    
    # 2. Run the Smart Order Routing Matrix across the fragmented books
    sor_engine.route_order(cl_ord_id, details, order_tracker)
    
    # 3. Final verification of final state accounting
    final_state = order_tracker.active_orders[cl_ord_id]
    print("\n" + "="*95)
    print("                        FINAL ROUTING STATE ACCOUNTING")
    print("="*95)
    print(f"Total Block Size Executed : {final_state['cum_qty']:,} / {final_state['quantity']:,} shares")
    print(f"Blended Volume Weighted Px: ${final_state['avg_px']:.4f}")
    print(f"Final Internal State ID   : OrdStatus={final_state['status']} (2 = FULLY_FILLED)")
    print("="*95 + "\n")
