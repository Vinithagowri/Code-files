# import logging
# import os
# import traceback
# import inspect
# import aiohttp
# import json
# import sys
# import asyncio
# import threading
# from dataclasses import dataclass,asdict
#
# # log_error_service_url = os.environ['LogError_Service_Url']
#
# logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
#
# @dataclass
# class DbDetails:
#     db_type: str = ''
#     case_id: str = ''
#     pageno: int = 0
#     loglevel: str = ''
#     status: str = ''
#     service: str = 'Vectorization'
#     exception: str = ''
#
#
# class InfoErrorFilter(logging.Filter):
#     def filter(self, record):
#         return record.levelno in (logging.INFO, logging.ERROR)
#
# logging.getLogger().addFilter(InfoErrorFilter())
#
# async def log_error_async(db_details):
#     try:
#         logging.info(f"DB Details: {json.dumps(db_details)}")
#         async with aiohttp.ClientSession() as session:
#             async with session.post(log_error_service_url,
#                     data={"dbvalues": json.dumps(db_details)},
#                     timeout=aiohttp.ClientTimeout(total=10)
#             ) as response:
#                 logging.info(f"Log response status: {response.status}")
#                 # response_text = await response.text()
#                 # logging.info(f"Response: {response_text}")
#     except Exception as e:
#         logging.error("Async logging failed: %s", str(e))
#
# def run_async_task_in_thread(db_details):
#     if sys.platform.startswith("win") and sys.version_info < (3, 9):
#         asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
#     loop = asyncio.new_event_loop()
#     asyncio.set_event_loop(loop)
#     loop.run_until_complete(log_error_async(db_details))
#
# def logging_info(message):
#     db_details = DbDetails()
#     db_details.loglevel= '2'
#     db_details.db_type = os.environ['DB_Type']
#     db_details.pageno = 1
#     db_details.case_id = '1234'
#     db_details.exception = message
#     db_details.status = 'INFO'
#     thread = threading.Thread(target=run_async_task_in_thread, args=(asdict(db_details),))
#     thread.start()
#     logging.info(f'Function Name: {inspect.stack()[1].function}: {message}')
#
# def logging_error(message=None):
#     if not message:
#         message = f'Exception Error: {traceback.format_exc()}'
#     else:
#         message = f'Exception Error: {message}'
#     db_details = DbDetails()
#     db_details.loglevel = '4'
#     db_details.db_type = os.environ['DB_Type']
#     db_details.pageno = 1
#     db_details.case_id = '1234'
#     db_details.exception = message
#     db_details.status = 'ERROR'
#     thread = threading.Thread(target=run_async_task_in_thread, args=(asdict(db_details),))
#     thread.start()
#     logging.error(message)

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