import os
import sys
import logging
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS

# DON'T CHANGE THIS !!!
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# Import configuration and database
from src.config import Config
from src.database import db_instance

# Import all route blueprints
from src.routes.user import user_bp
from src.routes.keywords import keywords_bp
from src.routes.niches import niches_bp
from src.routes.products import products_bp
from src.routes.market_pulse import market_pulse_bp
from src.routes.auth_routes import auth_bp

# Import Auth0 validator
from src.auth import init_auth0_validator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_app():
    """Application factory pattern"""
    # Lokasi build frontend. Bisa diubah lewat FRONTEND_DIST_DIR.
    default_dist = os.path.abspath(
        os.path.join(os.path.dirname(__file__), '..', '..', 'frontend', 'dist')
    )
    static_dir = os.getenv('FRONTEND_DIST_DIR', default_dist)
    app = Flask(__name__, static_folder=static_dir)
    
    # Load configuration
    app.config['SECRET_KEY'] = Config.SECRET_KEY
    app.config['AUTH0_DOMAIN'] = Config.AUTH0_DOMAIN
    app.config['AUTH0_AUDIENCE'] = Config.AUTH0_AUDIENCE
    app.config['AUTH0_CLIENT_ID'] = Config.AUTH0_CLIENT_ID
    app.config['AUTH0_CLIENT_SECRET'] = Config.AUTH0_CLIENT_SECRET
    
    # Initialize Auth0 validator
    init_auth0_validator(app)
    
    # Enable CORS for all routes
    CORS(app, origins="*", 
         allow_headers=['Content-Type', 'Authorization'],
         methods=['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'])
    
    # Register blueprints
    logger.info("Registering user_bp blueprint")
    app.register_blueprint(user_bp, url_prefix='/api')
    logger.info("Registering keywords_bp blueprint")
    app.register_blueprint(keywords_bp, url_prefix='/api')
    logger.info("Registering niches_bp blueprint")
    app.register_blueprint(niches_bp, url_prefix='/api')
    logger.info("Registering products_bp blueprint")
    app.register_blueprint(products_bp, url_prefix='/api')
    logger.info("Registering market_pulse_bp blueprint")
    app.register_blueprint(market_pulse_bp, url_prefix='/api/market')
    logger.info("Registering auth_bp blueprint")
    app.register_blueprint(auth_bp)
    logger.info("All blueprints registered successfully")
    
    # Health check endpoint
    @app.route('/api/health', methods=['GET'])
    def health_check():
        """Health check endpoint"""
        try:
            # Test database connection
            db = db_instance.get_database()
            if db is not None:
                db_status = 'connected'
            else:
                db_status = 'disconnected'
        except Exception as e:
            db_status = f'error: {str(e)}'
        
        return {
            'status': 'healthy',
            'database': db_status,
            'version': '1.0.0'
        }
    
    # API info endpoint
    @app.route('/api', methods=['GET'])
    def api_info():
        """API information endpoint"""
        return {
            'name': 'Niche Compass API',
            'version': '1.0.0',
            'description': 'API for Etsy niche research and product analysis',
            'endpoints': {
                'keywords': '/api/keywords/*',
                'niches': '/api/niches/*',
                'products': '/api/products/*',
                'users': '/api/users/*',
                'market_pulse': '/api/market/*',
                'auth': '/api/auth/*',
                'health': '/api/health'
            },
            'auth': {
                'domain': Config.AUTH0_DOMAIN,
                'audience': Config.AUTH0_AUDIENCE,
                'enabled': bool(Config.AUTH0_DOMAIN and Config.AUTH0_AUDIENCE)
            }
        }
    
    # Serve frontend files (hanya jika build frontend tersedia)
    def _frontend_index():
        index_path = os.path.join(app.static_folder, "index.html")
        if not os.path.isfile(index_path):
            return jsonify({
                'error': 'frontend_not_built',
                'message': 'Build frontend belum ada. Jalankan "npm run build" di folder frontend, '
                           'atau jalankan dev server dengan "npm run dev".'
            }), 404
        return send_from_directory(app.static_folder, "index.html")

    @app.route("/")
    def serve_root():
        return _frontend_index()

    @app.route("/<path:path>")
    def serve_static(path):
        # Jalur API yang tidak dikenal harus mengembalikan JSON, bukan halaman frontend
        if path == 'api' or path.startswith('api/'):
            return jsonify({'error': 'not_found', 'message': f'Endpoint /{path} tidak ditemukan'}), 404
        if os.path.isfile(os.path.join(app.static_folder, path)):
            return send_from_directory(app.static_folder, path)
        return _frontend_index()

    return app

# Create the Flask app
app = create_app()

if __name__ == '__main__':
    try:
        # Validate configuration
        Config.validate_config()
        logger.info("Configuration validated successfully")
    except ValueError as e:
        logger.warning(f"Configuration validation failed: {e}")
        logger.info("Some features may not work properly without proper configuration")
    
    # Initialize database connection
    try:
        db_instance.connect()
        logger.info("Database connection initialized")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        logger.info("Running in development mode without database")
    
    logger.info("Starting Niche Compass API server...")
    app.run(host='0.0.0.0', port=5000, debug=False)