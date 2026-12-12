import asyncio


async def _job(n):
    await asyncio.sleep(0)
    return n * n


def run_jobs(numbers):
    """Squares of the numbers, computed as async jobs, in input order."""
    async def main():
        return list(await asyncio.gather(*[_job(n) for n in numbers]))
    return asyncio.run(main())
