# admin_home/ai_runner.py
import os
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

# عدّل هذا المسار حسب مكان SmartCheckoutApp عندك
# مثال إن كانت داخل Smart_Checkout_Project/state_machine.py:
from Smart_Checkout_Project.state_machine import SmartCheckoutApp

def start_ai(cam_index=0):
    app = SmartCheckoutApp(cam_index=cam_index)
    app.run()
