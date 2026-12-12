import asyncio


@asyncio.coroutine
def _job(n):
    yield from asyncio.sleep(0)
    return n * n


def run_jobs(numbers):
    """Squares of the numbers, computed as async jobs, in input order."""
    loop = asyncio.get_event_loop()
    return loop.run_until_complete(asyncio.gather(*[_job(n) for n in numbers]))
