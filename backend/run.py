#!/usr/bin/env python3
"""
Quick start script for the backend server
"""
import os
import sys

if __name__ == '__main__':
    # Check Python version
    if sys.version_info < (3, 12):
        print("Error: Python 3.12.3 or higher is required")
        sys.exit(1)
    
    # Set default port if not in environment
    if 'PORT' not in os.environ:
        os.environ['PORT'] = '5000'
    
    # Import and run the app
    from app import app, socketio
    
    port = int(os.environ.get('PORT', 5000))
    print(f"Starting server on http://localhost:{port}")
    print("Press Ctrl+C to stop the server")
    
    socketio.run(app, host='0.0.0.0', port=port, debug=True)





