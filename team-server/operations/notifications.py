import logging
import os
import time


def notify_worker(wait=False):
    """PostgreSQL holds jobs durably. Redis wakes idle workers on submission."""
    url = os.getenv("TEAM_REDIS_URL")
    if url:
        import redis
        client = redis.Redis.from_url(url, socket_connect_timeout=1, socket_timeout=4)
        try:
            if wait:
                client.blpop("comparisons:pending", timeout=2)
            else:
                client.lpush("comparisons:pending", "1")
                client.ltrim("comparisons:pending", 0, 63)
            return
        except redis.RedisError:
            logging.getLogger(__name__).warning("Redis temporalmente inaccesible")
        finally:
            client.close()
    if wait:
        time.sleep(2)
