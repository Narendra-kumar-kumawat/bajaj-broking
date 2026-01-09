from flask import Flask, jsonify, request
import json
import random
from datetime import datetime

app = Flask(__name__)

# Initialize in-memory data storage
instruments = []
orders = []
trades = []
portfolio = {}
user_cash = 1000000.0  # 10 lakhs starting cash
order_counter = 1

def initialize_data():
    """Initialize sample data"""
    global instruments, portfolio
    
    # Sample instruments
    sample_instruments = [
        {"symbol": "RELIANCE", "exchange": "NSE", "instrument_type": "EQUITY", "last_traded_price": 2456.50},
        {"symbol": "TCS", "exchange": "NSE", "instrument_type": "EQUITY", "last_traded_price": 3450.75},
        {"symbol": "HDFCBANK", "exchange": "NSE", "instrument_type": "EQUITY", "last_traded_price": 1675.25},
        {"symbol": "INFY", "exchange": "NSE", "instrument_type": "EQUITY", "last_traded_price": 1512.80},
        {"symbol": "BAJFINANCE", "exchange": "NSE", "instrument_type": "EQUITY", "last_traded_price": 7250.40}
    ]
    
    instruments.extend(sample_instruments)
    
    # Sample portfolio holdings
    portfolio["RELIANCE"] = {
        "symbol": "RELIANCE",
        "quantity": 10,
        "average_price": 2400.0,
        "current_price": 2456.50
    }
    
    portfolio["TCS"] = {
        "symbol": "TCS",
        "quantity": 5,
        "average_price": 3400.0,
        "current_price": 3450.75
    }
    
    print("✓ Data initialized successfully")

# Home page
@app.route('/')
def home():
    return """
    <html>
    <head><title>Bajaj Trading SDK</title></head>
    <body>
        <h1>Welcome to Bajaj Trading SDK API</h1>
        <p>Available endpoints:</p>
        <ul>
            <li><a href="/api/v1/instruments">GET /api/v1/instruments</a> - Get all instruments</li>
            <li>POST /api/v1/orders - Place an order</li>
            <li><a href="/api/v1/orders">GET /api/v1/orders</a> - Get all orders</li>
            <li><a href="/api/v1/trades">GET /api/v1/trades</a> - Get executed trades</li>
            <li><a href="/api/v1/portfolio">GET /api/v1/portfolio</a> - Get portfolio holdings</li>
            <li><a href="/health">GET /health</a> - Health check</li>
        </ul>
        <p>Use tools like curl, Postman, or PowerShell to test POST endpoints.</p>
    </body>
    </html>
    """

# Health check endpoint
@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        "status": "healthy",
        "service": "Bajaj Trading SDK",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat()
    })

# 1. Instrument APIs
@app.route('/api/v1/instruments', methods=['GET'])
def get_instruments():
    """Get all tradable instruments"""
    try:
        response = {
            "success": True,
            "data": instruments,
            "message": "Success",
            "timestamp": datetime.now().isoformat()
        }
        return jsonify(response)
    except Exception as e:
        return jsonify({
            "success": False,
            "message": f"Error: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

# 2. Order Management APIs
@app.route('/api/v1/orders', methods=['POST'])
def place_order():
    """Place a new order"""
    global order_counter, user_cash
    
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                "success": False,
                "message": "Request body is empty",
                "timestamp": datetime.now().isoformat()
            }), 400
        
        # Validate required fields
        required_fields = ['symbol', 'order_type', 'order_style', 'quantity']
        for field in required_fields:
            if field not in data:
                return jsonify({
                    "success": False,
                    "message": f"Missing required field: {field}",
                    "timestamp": datetime.now().isoformat()
                }), 400
        
        symbol = data['symbol'].upper()
        
        # Find instrument
        instrument = None
        for instr in instruments:
            if instr['symbol'] == symbol:
                instrument = instr
                break
        
        if not instrument:
            return jsonify({
                "success": False,
                "message": f"Instrument not found: {symbol}",
                "timestamp": datetime.now().isoformat()
            }), 404
        
        # Validate quantity
        quantity = data['quantity']
        if not isinstance(quantity, int) or quantity <= 0:
            return jsonify({
                "success": False,
                "message": "Quantity must be a positive integer",
                "timestamp": datetime.now().isoformat()
            }), 400
        
        # Create order
        order_id = f"ORD{order_counter:06d}"
        order_counter += 1
        
        order = {
            "order_id": order_id,
            "user_id": "USER001",
            "symbol": symbol,
            "exchange": data.get('exchange', 'NSE'),
            "order_type": data['order_type'],
            "order_style": data['order_style'],
            "quantity": quantity,
            "price": data.get('price'),
            "status": "PLACED",
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        }
        
        # For market orders, execute immediately
        if data['order_style'] == 'MARKET':
            # Get execution price with random variation
            execution_price = instrument['last_traded_price']
            variation = random.uniform(-0.01, 0.01)  # ±1%
            execution_price = round(execution_price * (1 + variation), 2)
            
            order['status'] = 'EXECUTED'
            order['executed_price'] = execution_price
            order['executed_at'] = datetime.now().isoformat()
            
            # Record trade
            trade = {
                "trade_id": f"TRD{len(trades) + 1:06d}",
                "order_id": order_id,
                "symbol": symbol,
                "trade_type": data['order_type'],
                "quantity": quantity,
                "price": execution_price,
                "trade_time": datetime.now().isoformat()
            }
            trades.append(trade)
            
            # Update instrument price
            instrument['last_traded_price'] = execution_price
            
            # Update portfolio (simplified logic)
            if data['order_type'] == 'BUY':
                # For simplicity, just add to portfolio
                if symbol in portfolio:
                    portfolio[symbol]['quantity'] += quantity
                else:
                    portfolio[symbol] = {
                        "symbol": symbol,
                        "quantity": quantity,
                        "average_price": execution_price,
                        "current_price": execution_price
                    }
                
                # Update cash balance
                user_cash -= execution_price * quantity
            else:  # SELL
                if symbol in portfolio and portfolio[symbol]['quantity'] >= quantity:
                    portfolio[symbol]['quantity'] -= quantity
                    if portfolio[symbol]['quantity'] == 0:
                        del portfolio[symbol]
                    
                    # Update cash balance
                    user_cash += execution_price * quantity
        
        orders.append(order)
        
        response = {
            "success": True,
            "data": order,
            "message": "Order placed successfully",
            "timestamp": datetime.now().isoformat()
        }
        return jsonify(response), 201
        
    except Exception as e:
        return jsonify({
            "success": False,
            "message": f"Internal server error: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@app.route('/api/v1/orders', methods=['GET'])
def get_all_orders():
    """Get all orders"""
    try:
        response = {
            "success": True,
            "data": orders,
            "message": "Success",
            "timestamp": datetime.now().isoformat()
        }
        return jsonify(response)
    except Exception as e:
        return jsonify({
            "success": False,
            "message": f"Error: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@app.route('/api/v1/orders/<order_id>', methods=['GET'])
def get_order(order_id):
    """Get order by ID"""
    try:
        # Find order
        order = None
        for o in orders:
            if o['order_id'] == order_id:
                order = o
                break
        
        if not order:
            return jsonify({
                "success": False,
                "message": f"Order not found: {order_id}",
                "timestamp": datetime.now().isoformat()
            }), 404
        
        response = {
            "success": True,
            "data": order,
            "message": "Success",
            "timestamp": datetime.now().isoformat()
        }
        return jsonify(response)
    except Exception as e:
        return jsonify({
            "success": False,
            "message": f"Error: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

# 3. Trade APIs
@app.route('/api/v1/trades', methods=['GET'])
def get_trades():
    """Get executed trades"""
    try:
        response = {
            "success": True,
            "data": trades,
            "message": "Success",
            "timestamp": datetime.now().isoformat()
        }
        return jsonify(response)
    except Exception as e:
        return jsonify({
            "success": False,
            "message": f"Error: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

# 4. Portfolio APIs
@app.route('/api/v1/portfolio', methods=['GET'])
def get_portfolio():
    """Get portfolio holdings"""
    try:
        # Calculate values for each holding
        holdings = []
        for symbol, holding in portfolio.items():
            # Find current price
            current_price = holding['current_price']
            for instr in instruments:
                if instr['symbol'] == symbol:
                    current_price = instr['last_traded_price']
                    break
            
            current_value = holding['quantity'] * current_price
            invested_value = holding['quantity'] * holding['average_price']
            pnl = current_value - invested_value
            pnl_percentage = (pnl / invested_value * 100) if invested_value > 0 else 0
            
            holdings.append({
                "symbol": symbol,
                "quantity": holding['quantity'],
                "average_price": round(holding['average_price'], 2),
                "current_price": round(current_price, 2),
                "invested_value": round(invested_value, 2),
                "current_value": round(current_value, 2),
                "pnl": round(pnl, 2),
                "pnl_percentage": round(pnl_percentage, 2)
            })
        
        # Calculate totals
        total_invested = sum(h['invested_value'] for h in holdings)
        total_current = sum(h['current_value'] for h in holdings)
        total_pnl = total_current - total_invested
        total_pnl_percentage = (total_pnl / total_invested * 100) if total_invested > 0 else 0
        
        portfolio_data = {
            "holdings": holdings,
            "summary": {
                "total_invested": round(total_invested, 2),
                "total_current_value": round(total_current, 2),
                "total_pnl": round(total_pnl, 2),
                "total_pnl_percentage": round(total_pnl_percentage, 2),
                "cash_balance": round(user_cash, 2),
                "net_worth": round(total_current + user_cash, 2)
            }
        }
        
        response = {
            "success": True,
            "data": portfolio_data,
            "message": "Success",
            "timestamp": datetime.now().isoformat()
        }
        return jsonify(response)
    except Exception as e:
        return jsonify({
            "success": False,
            "message": f"Error: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

if __name__ == '__main__':
    # Initialize data
    initialize_data()
    
    # Print startup information
    print("=" * 60)
    print("BAJAJ TRADING SDK API")
    print("=" * 60)
    print(f"Server starting on: http://localhost:5000")
    print(f"API Base URL: http://localhost:5000/api/v1")
    print("\nAvailable endpoints:")
    print("  GET  /                    - Home page")
    print("  GET  /health              - Health check")
    print("  GET  /api/v1/instruments  - Get all instruments")
    print("  POST /api/v1/orders       - Place a new order")
    print("  GET  /api/v1/orders       - Get all orders")
    print("  GET  /api/v1/orders/<id>  - Get order by ID")
    print("  GET  /api/v1/trades       - Get executed trades")
    print("  GET  /api/v1/portfolio    - Get portfolio holdings")
    print("=" * 60)
    
    # Run the app
    app.run(host='0.0.0.0', port=5000, debug=True)