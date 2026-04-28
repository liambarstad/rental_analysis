import time
import logging
import sys
from pathlib import Path

def setup_logger(logger_name='data_pipeline', execution_log_dir='./pipeline_executions'):
    logger = logging.getLogger(logger_name)
    
    # Python Script Fix: Instead of clearing handlers (which was for Jupyter cell re-runs),
    # we return early if handlers exist. This prevents duplicate logs if setup_logger 
    # is accidentally called multiple times across different modules in your project.
    if logger.hasHandlers():
        return logger
        
    logger.setLevel(logging.DEBUG) 
    logger.propagate = False
    
    formatter = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(message)s', 
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Console Handler (stdout)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File Handler (Disk)
    # Refactored to utilize the pathlib.Path module you imported
    log_dir = Path(execution_log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # Added a .log extension so the output files are easily readable by text editors
    log_file = log_dir / f'{int(time.time())}.log'
    
    file_handler = logging.FileHandler(log_file, mode='a')
    file_handler.setLevel(logging.DEBUG) 
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    return logger