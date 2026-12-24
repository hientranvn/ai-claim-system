#!/bin/bash
# Start the whole claim system: rules engine + 3 web apps. Press Ctrl+C to stop everything.
cd "$(dirname "$0")"
source .venv/bin/activate
trap 'kill 0' EXIT
# Always use the light red theme, even if the Mac is in dark mode or the hidden .streamlit folder is missing
THEME="--theme.base light --theme.primaryColor #DA291C --theme.backgroundColor #FFFFFF --theme.secondaryBackgroundColor #F4F4F5 --theme.textColor #1A1A1A --client.toolbarMode minimal"
python rules_engine.py --watch &
streamlit run customer_app.py  --server.port 8501 --server.headless true $THEME &
streamlit run officer_app.py   --server.port 8502 --server.headless true $THEME &
streamlit run dashboard_app.py --server.port 8503 --server.headless true $THEME &
sleep 4
echo ""
echo "Customer portal : http://localhost:8501"
echo "Claim officer   : http://localhost:8502"
echo "Dashboard       : http://localhost:8503"
echo "Press Ctrl+C to stop all apps."
wait
