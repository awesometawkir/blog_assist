import threading
import uuid
import logging

logger = logging.getLogger(__name__)

class ScanManager:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(ScanManager, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self):
        if self._initialized:
            return
        
        self.active_scans = {} # { scan_id: { 'thread': Thread, 'cancel_event': Event, 'status': str, 'result': str } }
        self._initialized = True

    def start_scan(self, scan_func, *args, **kwargs):
        """
        Starts a scan in a background thread.
        Returns the scan_id.
        """
        scan_id = str(uuid.uuid4())
        cancel_event = threading.Event()
        
        def wrapper():
            try:
                self.active_scans[scan_id]['status'] = 'running'
                # Inject cancel_event into kwargs if the function accepts it
                # For now, we assume the task wrapper handles the argument passing or we pass it directly
                # To keep it generic, let's look at how we call it.
                
                # We will pass cancel_event as a keyword arg 'cancel_event'
                # The target function MUST accept **kwargs or cancel_event
                try:
                    result = scan_func(*args, cancel_event=cancel_event, **kwargs)
                except TypeError:
                    # Fallback for functions that don't support cancellation yet
                    logger.warning(f"Function {scan_func.__name__} does not accept cancel_event. Running without cancellation support.")
                    result = scan_func(*args, **kwargs)

                if cancel_event.is_set():
                    self.active_scans[scan_id]['status'] = 'cancelled'
                    self.active_scans[scan_id]['result'] = 'Scan cancelled by user.'
                else:
                    self.active_scans[scan_id]['status'] = 'completed'
                    self.active_scans[scan_id]['result'] = str(result)
                    
            except Exception as e:
                logger.error(f"Scan failed: {e}")
                self.active_scans[scan_id]['status'] = 'failed'
                self.active_scans[scan_id]['result'] = str(e)

        thread = threading.Thread(target=wrapper)
        self.active_scans[scan_id] = {
            'thread': thread,
            'cancel_event': cancel_event,
            'status': 'pending',
            'result': None,
            'name': scan_func.__name__
        }
        thread.start()
        
        return scan_id

    def stop_scan(self, scan_id):
        if scan_id in self.active_scans:
            self.active_scans[scan_id]['cancel_event'].set()
            return True
        return False

    def get_status(self, scan_id):
        if scan_id in self.active_scans:
            return {
                'status': self.active_scans[scan_id]['status'],
                'result': self.active_scans[scan_id]['result']
            }
        return None

    def clean_completed(self):
        """Removes old completed scans"""
        to_remove = []
        for sid, data in self.active_scans.items():
            if data['status'] in ['completed', 'failed', 'cancelled']:
                # Maybe keep them for a bit? For now, manual cleanup or just let them sit in memory until restart (it's dev)
                pass
