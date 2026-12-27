"""Workload for ShopLite. PROFILE=gradual increases the users step by step."""
import os
import random

from locust import FastHttpUser, LoadTestShape, between, task


class Shopper(FastHttpUser):
    """Mostly opens the home page, sometimes looks at orders or buys something."""

    wait_time = between(0.5, 1.5)

    @task(10)
    def home(self):
        self.client.get("/", name="Home page")

    @task(2)
    def orders(self):
        self.client.get("/orders", name="Orders page")

    @task(1)
    def buy(self):
        form = {"customer": "Load Test", "product_id": random.randint(1, 120), "quantity": 1}
        with self.client.post("/orders", data=form, name="Place order", catch_response=True) as reply:
            if "placed for" not in (reply.text or ""):
                reply.failure("Order was not placed")


if os.environ.get("PROFILE") == "gradual":

    class Steps(LoadTestShape):
        """(end time in seconds, users)"""

        stages = [(60, 3), (150, 10), (270, 20), (420, 30), (480, 3)]

        def tick(self):
            for end, users in self.stages:
                if self.get_run_time() < end:
                    return users, 5
            return None
