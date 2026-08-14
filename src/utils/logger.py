import logging
import queue
from datetime import datetime

class UILogHandler(logging.Handler):
    """
    A custom logging handler that sends logs to a queue 
    so the UI can poll them.
    """
    def __init__(self, msg_queue):
        super().__init__()
        self.msg_queue = msg_queue

    def emit(self, record):
        try:
            msg = self.format(record)
            # Send a specific action dict for the UI to consume
            self.msg_queue.put({
                'action': 'log', 
                'data': msg, 
                'level': record.levelname
            })
            
            # If it's a user-facing status update (INFO or above), 
            # we might also want to update the status bar
            if hasattr(record, 'status') and record.status:
                 self.msg_queue.put({
                    'action': 'update_status', 
                    'data': record.getMessage()
                })
        except Exception:
            self.handleError(record)

def setup_logger(msg_queue=None):
    """
    Sets up the application logger.
    """
    logger = logging.getLogger("YouTubeDownloader")
    logger.setLevel(logging.DEBUG)
    
    # Simple formatting
    formatter = logging.Formatter('%(asctime)s - [%(levelname)s] - %(message)s', datefmt='%H:%M:%S')

    # Console Handler (for dev/debugging)
    console = logging.StreamHandler()
    console.setFormatter(formatter)
    logger.addHandler(console)

    if msg_queue:
        ui_handler = UILogHandler(msg_queue)
        ui_handler.setFormatter(formatter)
        logger.addHandler(ui_handler)

    return logger

def get_logger():
    return logging.getLogger("YouTubeDownloader")
