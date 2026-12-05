import asyncio

background_tasks_pool: set[asyncio.Task] = set()

def enqueue_background_task(coro):
    task = asyncio.create_task(coro)
    background_tasks_pool.add(task)
    task.add_done_callback(background_tasks_pool.discard)