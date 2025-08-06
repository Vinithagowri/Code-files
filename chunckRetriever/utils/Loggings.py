import logging
import traceback
import inspect

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
class InfoErrorFilter(logging.Filter):
    def filter(self, record):
        return record.levelno in (logging.INFO, logging.ERROR)
logging.getLogger().addFilter(InfoErrorFilter())


def logging_info(message):
    logging.info(f'Function Name: {inspect.stack()[1].function}: {message}')


def logging_error(message=None):
    if not message:
        logging.error(f'Exception Error: {traceback.format_exc()}')
    else:
        logging.error(f'Exception Error: {message}')