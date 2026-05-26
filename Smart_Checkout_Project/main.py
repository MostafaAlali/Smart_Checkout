import os
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
from state_machine import SmartCheckoutApp

if __name__ == "__main__":
    app = SmartCheckoutApp(cam_index=0)  
    app.run()
