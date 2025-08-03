#!/bin/bash

# Activate the virtual environment
source .venv/bin/activate

# Set the FLASK_APP environment variable to the name of your main application file
export FLASK_APP=main.py

# Run the Flask development server on a different port
flask run --port=8080